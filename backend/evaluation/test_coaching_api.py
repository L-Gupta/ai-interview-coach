"""Exercise real auth, résumé upload, and persisted coaching over the API."""

from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from docx import Document
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from api.v1 import interview
from core.config import settings
from database.session import get_db
from main import app
from models.database import Base, InterviewSession, QuestionAnswer


class CoachingApiTests(unittest.TestCase):
    def _enter(self, manager):
        value = manager.__enter__()
        self.addCleanup(manager.__exit__, None, None, None)
        return value

    def setUp(self):
        temp = self._enter(tempfile.TemporaryDirectory())
        self.temp_path = Path(temp)
        engine = create_engine(
            f"sqlite:///{self.temp_path / 'test.db'}",
            connect_args={"check_same_thread": False},
        )
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        self.db_factory = sessionmaker(bind=engine)

        def get_test_db():
            with self.db_factory() as db:
                yield db

        self._enter(patch.dict(app.dependency_overrides, {get_db: get_test_db}))
        self._enter(patch.object(settings, "UPLOAD_DIR", str(self.temp_path / "uploads")))
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.owner = self._register("owner")
        self.other = self._register("other")
        document = Document()
        document.add_paragraph("Built a synthetic incident dashboard.")
        buffer = BytesIO()
        document.save(buffer)
        upload = self.client.post(
            "/api/v1/file/upload-resume",
            files={"file": ("resume.docx", buffer.getvalue())},
            headers=self.owner,
        )
        self.assertEqual(upload.status_code, 200, upload.text)
        self.resume_id = upload.json()["resume_id"]

    def _register(self, username):
        credentials = {"username": username, "password": "test-password"}
        registration = self.client.post(
            "/api/v1/auth/register",
            json={**credentials, "email": f"{username}@example.com"},
        )
        self.assertEqual(registration.status_code, 201, registration.text)
        login = self.client.post("/api/v1/auth/login", json=credentials)
        self.assertEqual(login.status_code, 200, login.text)
        return {"Authorization": f"Bearer {login.json()['access_token']}"}

    def _start(self, enabled=False, headers=None):
        return self.client.post("/api/v1/interview/start", headers=headers or self.owner, json={
            "resume_id": self.resume_id, "job_role": "Site Reliability Engineer",
            "allow_model_feedback": enabled,
        })

    def _question(self, path):
        response = self.client.get(path + "/question", headers=self.owner)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def _submit(self, path, question, answer="Built a synthetic incident dashboard."):
        return self.client.post(path + "/answer", headers=self.owner, data={
            "question_number": question["question_number"],
            "question_text": question["question_text"],
            "answer_text": answer,
        })

    def test_private_session_and_idempotent_submit_without_model(self):
        self.assertEqual(self._start(headers=self.other).status_code, 404)
        session_id = self._start().json()["session_id"]
        path = f"/api/v1/interview/{session_id}"
        first = self._question(path)
        self.assertEqual(first, self._question(path))
        self.assertEqual(self.client.get(path + "/report", headers=self.other).status_code, 404)
        self.assertEqual(self.client.get(path + "/question", headers=self.other).status_code, 404)
        self.assertEqual(self.client.get("/reports/private", headers=self.owner).status_code, 404)
        self.assertEqual(self._submit(path, {**first, "question_text": "User override"}).status_code, 409)
        with patch.object(interview, "gemini_judge") as judge:
            submit = self._submit(path, first)
            self.assertEqual(submit.status_code, 200, submit.text)
            self.assertEqual(submit.json()["analysis"]["assessment"]["reason"], "model_disabled")
            self.assertEqual(self._submit(path, first).json(), submit.json())
            self.assertEqual(self._submit(path, first, "edited answer").status_code, 409)
            judge.assert_not_called()
        with self.db_factory() as db:
            self.assertEqual(db.query(QuestionAnswer).count(), 1)
        self.assertEqual(self._question(path)["question_number"], 2)
        self.assertEqual(self.client.post(path + "/end", headers=self.owner).json()["status"], "completed")
        report = self.client.get(path + "/report", headers=self.owner).json()
        self.assertEqual(report["status"], "completed")
        self.assertEqual(len(report["turns"]), 1)
        self.assertEqual(report["turns"][0]["answer_text"], "Built a synthetic incident dashboard.")

    def test_earlier_session_keeps_its_answers_and_can_complete_coaching(self):
        session_id = self._start().json()["session_id"]
        path = f"/api/v1/interview/{session_id}"
        with self.db_factory() as db:
            session = db.query(InterviewSession).filter_by(session_id=session_id).one()
            session.agent_memory = {}
            session.current_question_index = 1
            db.add(QuestionAnswer(
                session_id=session.id, question_number=1, question_text="Earlier question",
                answer_text="Earlier answer",
            ))
            db.commit()
        for number in range(2, 7):
            question = self._question(path)
            self.assertEqual(question["question_number"], number)
            result = self._submit(path, question).json()
            self.assertEqual(result["interview_complete"], number == 6)
        report = self.client.get(path + "/report", headers=self.owner).json()
        self.assertEqual(report["turns"][0]["text"], "Earlier question")
        self.assertIsNone(report["turns"][0]["assessment"])
        self.assertEqual(report["turns"][0]["answer_text"], "Earlier answer")
        self.assertEqual(len(report["turns"]), 6)

    def test_failed_model_then_grounded_feedback_and_automatic_completion(self):
        path = f"/api/v1/interview/{self._start(enabled=True).json()['session_id']}"
        with patch.object(interview, "gemini_judge", side_effect=TimeoutError) as judge:
            first = self._submit(path, self._question(path)).json()
            self.assertEqual(first["analysis"]["assessment"]["reason"], "model_unavailable")
            data = judge.call_args.args[1]
            self.assertIn("Built a synthetic incident dashboard.", data["resume"])
            self.assertTrue(data["resume_complete"])

        def fake_judge(_, data):
            return {
                "rubric": [
                    {"criterion": key, "level": "partial", "evidence": data["answer"]}
                    for key in ("relevance", "specificity", "reasoning")
                ],
                "claims": [
                    {"claim": data["answer"], "status": "supported", "evidence": data["answer"]},
                ],
            }

        with patch.object(interview, "gemini_judge", side_effect=fake_judge) as judge:
            for number in range(2, 6):
                question = self._question(path)
                self.assertEqual(question["question_number"], number)
                result = self._submit(path, question).json()
                self.assertEqual(result["analysis"]["assessment"]["status"], "assessed")
                self.assertEqual(result["interview_complete"], number == 5)
            self.assertEqual(judge.call_count, 4)
        report = self.client.get(path + "/report", headers=self.owner).json()
        self.assertEqual(report["status"], "completed")
        self.assertEqual(len(report["turns"]), 5)
        self.assertEqual(len({turn["competency"] for turn in report["turns"]}), 4)
        self.assertEqual(len({turn["text"] for turn in report["turns"]}), 5)
        self.assertEqual(self.client.get(path + "/question", headers=self.owner).status_code, 400)


if __name__ == "__main__":
    unittest.main()
