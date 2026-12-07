"""Regression tests for private local resume extraction and ownership."""
from contextlib import ExitStack
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import fitz
from docx import Document
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from auth.dependencies import get_current_active_user
from core.config import settings
from database.session import get_db
from file.agentic_file_router import router
from file.resume_text import load_resume_text
from models.database import Base, Resume, User


class ResumeUploadTests(TestCase):
    def setUp(self):
        scope = ExitStack()
        self.addCleanup(scope.close)
        temporary = scope.enter_context(TemporaryDirectory())
        self.uploads = Path(temporary) / "uploads"
        scope.enter_context(patch.object(settings, "UPLOAD_DIR", str(self.uploads)))
        self.engine = create_engine(f"sqlite:///{temporary}/test.db")
        self.addCleanup(self.engine.dispose)
        Base.metadata.create_all(self.engine)
        self.sessions = sessionmaker(bind=self.engine)

        def override_db():
            with self.sessions() as session:
                yield session

        self.user = User(id=1)
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_db] = override_db
        self.client = scope.enter_context(TestClient(app))
        unauthenticated = self.client.get("/resume-status/any")
        self.assertIn(unauthenticated.status_code, {401, 403})
        app.dependency_overrides[get_current_active_user] = lambda: self.user

    def test_uploads_get_unique_ids_and_are_private(self):
        document = Document()
        document.add_paragraph("Built a cache.")
        cell = document.add_table(rows=1, cols=1).cell(0, 0)
        cell.text = "Reduced latency by 20%."
        stream = BytesIO()
        document.save(stream)

        def upload():
            return self.client.post(
                "/upload-resume",
                data={"resume_id": "duplicate"},
                files={"file": ("resume.docx", stream.getvalue())},
            )

        first, second = upload(), upload()
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        resume_id = first.json()["resume_id"]
        self.assertNotEqual(resume_id, second.json()["resume_id"])
        self.assertEqual(self.client.get(f"/resume-status/{resume_id}").status_code, 200)
        with self.sessions() as session:
            stored = session.query(Resume).filter_by(resume_id=resume_id).one()
            self.assertEqual(stored.user_id, 1)
            text, complete = load_resume_text(stored.file_path)
            self.assertTrue(complete)
            self.assertIn("Reduced latency by 20%.", text)
            self.assertEqual(Path(stored.file_path).stat().st_mode & 0o777, 0o600)

        self.user = User(id=2)
        self.assertEqual(self.client.get(f"/resume-status/{resume_id}").status_code, 404)
        self.assertEqual(self.client.post(f"/reprocess-resume/{resume_id}").status_code, 404)
        self.assertEqual(self.client.get(f"/pipeline-logs/{resume_id}").status_code, 404)

    def test_pdf_with_unreadable_page_marks_partial(self):
        with fitz.open() as document:
            page = document.new_page()
            page.insert_text((50, 50), "Deployed a test service.")
            document.new_page()
            data = document.tobytes()
        response = self.client.post("/upload-resume", files={"file": ("resume.pdf", data)})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["text_complete"])

    def test_pdf_with_image_and_body_text_marks_partial(self):
        with fitz.open() as document:
            page = document.new_page()
            page.insert_text((50, 50), "Deployed a test service.")
            pixel = fitz.Pixmap(fitz.csRGB, 1, 1, b"\x00\x00\x00", False)
            page.insert_image(fitz.Rect(50, 60, 100, 110), pixmap=pixel)
            data = document.tobytes()
        response = self.client.post("/upload-resume", files={"file": ("resume.pdf", data)})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["text_complete"])

    def test_pdf_with_annotation_and_body_text_marks_partial(self):
        with fitz.open() as document:
            page = document.new_page()
            page.insert_text((50, 50), "Deployed a test service.")
            page.add_text_annot((50, 90), "Reduced response times.")
            data = document.tobytes()
        response = self.client.post("/upload-resume", files={"file": ("resume.pdf", data)})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["text_complete"])

    def test_invalid_or_oversized_upload_does_not_leave_files(self):
        response = self.client.post(
            "/upload-resume", files={"file": ("resume.pdf", b"not a pdf")}
        )
        self.assertEqual(response.status_code, 422)
        with patch.object(settings, "MAX_UPLOAD_SIZE", 3):
            response = self.client.post(
                "/upload-resume", files={"file": ("resume.pdf", b"too large")}
            )
        self.assertEqual(response.status_code, 413)
        self.assertEqual(list(self.uploads.iterdir()), [])
        with self.sessions() as session:
            self.assertEqual(session.query(Resume).count(), 0)
