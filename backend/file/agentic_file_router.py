"""Authenticated endpoints for storing resumes and checking their availability."""
import os
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from auth.dependencies import get_current_active_user
from core.config import settings
from database.session import get_db
from file.resume_text import load_resume_text
from models.database import Resume, User


router = APIRouter(tags=["Resume upload"])


def _owned_resume(db: Session, user: User, resume_id: str) -> Resume:
    """Find the resume through the authenticated owner's records."""
    resume = db.query(Resume).filter_by(user_id=user.id, resume_id=resume_id).first()
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found")
    return resume


def _resume_status(resume: Resume) -> dict:
    """Describe the local extraction status with public metadata only."""
    return {
        "resume_id": resume.resume_id,
        "filename": resume.filename,
        "uploaded_at": resume.uploaded_at,
        "processed": resume.processed,
        "status": "success" if resume.processed else "incomplete",
        "overall_status": "complete" if resume.processed else "incomplete",
    }


@router.post("/upload-resume")
def upload_resume(
    file: UploadFile = File(...),
    resume_id: str = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Store and validate PDF/DOCX locally with a server-generated identifier."""
    original_name = Path(file.filename or "").name
    extension = Path(original_name).suffix.lower()
    if extension not in {".pdf", ".docx"}:
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are allowed")

    # Keep accepting legacy callers' optional form field. Use server-owned IDs
    # and paths even when two users upload with the same client identifier.
    document_id = uuid4().hex
    upload_dir = Path(settings.UPLOAD_DIR).resolve()
    upload_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    stored_path = upload_dir / f"{document_id}{extension}"

    descriptor = os.open(stored_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    committed = False
    try:
        written = 0
        with os.fdopen(descriptor, "wb") as destination:
            while block := file.file.read(64 * 1024):
                written += len(block)
                if written > settings.MAX_UPLOAD_SIZE:
                    raise HTTPException(status_code=413, detail="Resume exceeds the upload limit")
                destination.write(block)

        text, complete = load_resume_text(str(stored_path))
        if not text:
            raise HTTPException(status_code=422, detail="Resume has no readable PDF or DOCX text")
        resume = Resume(
            resume_id=document_id,
            user_id=current_user.id,
            filename=original_name,
            file_path=str(stored_path),
            processed=True,
        )
        db.add(resume)
        db.flush()
        response = _resume_status(resume)
        db.commit()
        committed = True
        return {
            **response,
            "message": "Resume processed locally",
            "text_complete": complete,
        }
    finally:
        if not committed:
            db.rollback()
            stored_path.unlink(missing_ok=True)


@router.get("/resume-status/{resume_id}")
def check_resume_status(
    resume_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Get extraction status for a resume owned by the authenticated user."""
    return _resume_status(_owned_resume(db, current_user, resume_id))


@router.post("/reprocess-resume/{resume_id}")
def reprocess_resume(
    resume_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Validate a previously stored resume without external processing."""
    resume = _owned_resume(db, current_user, resume_id)
    text, complete = load_resume_text(resume.file_path)
    resume.processed = bool(text)
    db.commit()
    return {**_resume_status(resume), "text_complete": complete}


@router.get("/pipeline-logs/{resume_id}")
def get_pipeline_logs(
    resume_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Return availability metadata without exposing resume content or traces."""
    resume = _owned_resume(db, current_user, resume_id)
    return {**_resume_status(resume), "message": "Local extraction provides status metadata only"}
