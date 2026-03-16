from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, status
from rq import Retry
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models.models import CodeSession, Execution
from app.schemas.code_sessions import (
    CodeSessionResponse,
    CreateCodeSessionRequest,
    RunCodeResponse,
    UpdateCodeSessionRequest,
)
from app.services.execution_worker import execute_code_job
from app.services.queue import get_queue, get_redis_connection
from app.services.rate_limit import RateLimitExceeded, enforce_run_rate_limit

router = APIRouter(prefix="/code-sessions", tags=["code-sessions"])
settings = get_settings()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _validate_language(language: str) -> str:
    normalized = language.lower().strip()
    if normalized not in settings.supported_languages:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported language '{language}'. Allowed: {settings.supported_languages}",
        )
    return normalized


@router.post("", response_model=CodeSessionResponse, status_code=status.HTTP_201_CREATED)
def create_code_session(payload: CreateCodeSessionRequest, db: Session = Depends(get_db)):
    language = _validate_language(payload.language or settings.default_language)
    template_code = payload.template_code or "print('Hello World')"

    session = CodeSession(language=language, source_code=template_code, status="ACTIVE")
    db.add(session)
    db.commit()
    db.refresh(session)

    return CodeSessionResponse(session_id=session.id, status=session.status)


@router.patch("/{session_id}", response_model=CodeSessionResponse)
def update_code_session(session_id: str, payload: UpdateCodeSessionRequest, db: Session = Depends(get_db)):
    session = db.get(CodeSession, session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    if payload.language:
        session.language = _validate_language(payload.language)
    session.source_code = payload.source_code
    session.updated_at = utcnow()

    db.commit()
    return CodeSessionResponse(session_id=session.id, status=session.status)


@router.post("/{session_id}/run", response_model=RunCodeResponse, status_code=status.HTTP_202_ACCEPTED)
def run_code(
    session_id: str,
    db: Session = Depends(get_db),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    session = db.get(CodeSession, session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    try:
        enforce_run_rate_limit(
            get_redis_connection(),
            session_id=session_id,
            max_runs_per_minute=settings.run_rate_limit_per_minute,
        )
    except RateLimitExceeded as ex:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(ex)) from ex

    if idempotency_key:
        existing = (
            db.query(Execution)
            .filter(Execution.session_id == session_id, Execution.idempotency_key == idempotency_key)
            .first()
        )
        if existing is not None:
            return RunCodeResponse(execution_id=existing.id, status=existing.status)

    execution = Execution(
        session_id=session_id,
        idempotency_key=idempotency_key,
        status="QUEUED",
        queued_at=utcnow(),
    )
    db.add(execution)
    db.commit()
    db.refresh(execution)

    retry = Retry(max=settings.job_max_retries, interval=[2, 5])
    job = get_queue().enqueue(
        execute_code_job,
        execution.id,
        retry=retry,
        job_timeout=settings.execution_timeout_seconds + 5,
    )

    execution.rq_job_id = job.id
    try:
        db.commit()
    except IntegrityError:
        db.rollback()

    return RunCodeResponse(execution_id=execution.id, status=execution.status)
