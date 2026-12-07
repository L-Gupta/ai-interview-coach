"""Owner-bound practice sessions, with the database as the source of truth."""

from datetime import datetime
import uuid

from fastapi import APIRouter, Depends, Form, HTTPException
from sqlalchemy import update
from sqlalchemy.orm import Session

from agents.coaching import ANSWER_LIMIT, TURN_LIMIT, assess_answer, next_question
from agents.coaching_model import gemini_judge
from auth.dependencies import get_current_active_user
from database.session import get_db
from file.resume_text import load_resume_text
from models.database import InterviewSession, QuestionAnswer, Resume, User
from models.schemas import InterviewSessionCreate, InterviewSessionResponse, QuestionResponse

router = APIRouter(prefix="/interview", tags=["Interview"])


def _owned_session(db: Session, session_id: str, user: User) -> InterviewSession:
    session = db.query(InterviewSession).filter_by(session_id=session_id, user_id=user.id).first()
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


def _turns(session: InterviewSession) -> list:
    return (session.agent_memory or {}).get("coaching_turns", [])


def _next(session: InterviewSession) -> dict:
    return next_question(_turns(session), session.job_role)


@router.post("/start", response_model=InterviewSessionResponse)
def start_interview(
    session_data: InterviewSessionCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter_by(
        resume_id=session_data.resume_id, user_id=current_user.id,
    ).first()
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found")
    session = InterviewSession(
        session_id=str(uuid.uuid4()),
        user_id=current_user.id,
        resume_id=resume.id,
        job_role=session_data.job_role.strip(),
        status="active",
        questions_asked=[],
        current_question_index=0,
        agent_memory={"allow_model_feedback": session_data.allow_model_feedback},
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.get("/{session_id}/question", response_model=QuestionResponse)
def get_next_question(
    session_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    session = _owned_session(db, session_id, current_user)
    if session.status != "active":
        raise HTTPException(status_code=400, detail="Interview session is not active")
    question = _next(session)
    return {
        "question_number": session.current_question_index + 1,
        "question_text": question["text"],
        "competency": question["competency"],
        "session_id": session_id,
    }


def _answer_response(assessment: dict, complete: bool) -> dict:
    return {
        "status": "success",
        "message": "Answer submitted successfully",
        "analysis": {
            "assessment": assessment, "audio_analysis": {}, "video_analysis": {}, "integrity_check": {},
        },
        "interview_complete": complete,
    }


@router.post("/{session_id}/answer")
def submit_answer(
    session_id: str,
    question_number: int = Form(..., ge=1),
    question_text: str = Form(...),
    answer_text: str = Form(..., max_length=ANSWER_LIMIT),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Assess the server's question and commit the turn only once."""
    session = _owned_session(db, session_id, current_user)
    turns = _turns(session)
    if question_number <= session.current_question_index:
        saved = next((turn for turn in turns if turn["question_number"] == question_number), None)
        if saved is not None:
            record = db.query(QuestionAnswer).filter_by(
                session_id=session.id, question_number=question_number,
            ).first()
            if record and record.question_text == question_text and record.answer_text == answer_text:
                return _answer_response(saved["assessment"], session.status == "completed")
        raise HTTPException(status_code=409, detail="This question has already been answered")

    if session.status != "active" or question_number != session.current_question_index + 1:
        raise HTTPException(status_code=409, detail="This question is not pending")
    question = _next(session)
    if question_text != question["text"]:
        raise HTTPException(status_code=409, detail="Question changed. Reload the current question.")

    memory = dict(session.agent_memory or {})
    role, db_id, previous_index = session.job_role, session.id, session.current_question_index
    questions_asked = session.questions_asked or []
    judge = None
    path = None
    if memory.get("allow_model_feedback"):
        judge = gemini_judge
        if session.resume and session.resume.user_id == current_user.id:
            path = session.resume.file_path
    # Release the read transaction before parsing or calling the provider.
    db.rollback()

    resume, complete_resume = load_resume_text(path) if path else ("", False)
    assessment = assess_answer(
        question, answer_text, resume, judge, resume_complete=complete_resume, role=role,
    )
    turns = turns + [{**question, "assessment": assessment, "question_number": question_number}]
    memory["coaching_turns"] = turns
    complete = len(turns) >= TURN_LIMIT
    changed = db.execute(
        update(InterviewSession).where(
            InterviewSession.id == db_id,
            InterviewSession.current_question_index == previous_index,
            InterviewSession.status == "active",
        ).values(
            current_question_index=question_number,
            agent_memory=memory,
            questions_asked=questions_asked + [question["text"]],
            status="completed" if complete else "active",
            completed_at=datetime.utcnow() if complete else None,
        )
    )
    if changed.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=409, detail="Session advanced. Reload before submitting.")
    db.add(QuestionAnswer(
        session_id=db_id, question_number=question_number,
        question_text=question["text"], answer_text=answer_text,
    ))
    db.commit()
    return _answer_response(assessment, complete)


@router.get("/{session_id}/status")
def get_session_status(
    session_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    session = _owned_session(db, session_id, current_user)
    return {
        "session_id": session_id,
        "status": session.status,
        "current_question": session.current_question_index,
        "is_complete": session.status == "completed",
    }


@router.get("/{session_id}/report")
def get_report(
    session_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    session = _owned_session(db, session_id, current_user)
    turns = _turns(session)
    first_coaching_number = turns[0]["question_number"] if turns else session.current_question_index + 1
    records = db.query(QuestionAnswer).filter_by(session_id=session.id).order_by(
        QuestionAnswer.question_number, QuestionAnswer.id,
    ).all()
    legacy_turns = [
        {
            "question_number": record.question_number, "text": record.question_text,
            "competency": "earlier practice", "assessment": None, "answer_text": record.answer_text,
        }
        for record in records if record.question_number < first_coaching_number
    ]
    answers = {record.question_number: record.answer_text for record in records}
    coaching_turns = [
        {**turn, "answer_text": answers.get(turn["question_number"])}
        for turn in turns
    ]
    return {
        "session_id": session_id, "job_role": session.job_role,
        "status": session.status, "turns": legacy_turns + coaching_turns,
    }


@router.post("/{session_id}/end")
def end_interview(
    session_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    session = _owned_session(db, session_id, current_user)
    db.execute(
        update(InterviewSession)
        .where(InterviewSession.id == session.id, InterviewSession.status == "active")
        .values(status="completed", completed_at=datetime.utcnow())
    )
    db.commit()
    return {"status": session.status}
