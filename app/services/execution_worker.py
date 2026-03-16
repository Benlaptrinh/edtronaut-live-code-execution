import logging
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models.models import Execution

settings = get_settings()
logger = logging.getLogger(__name__)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _python_preexec(memory_mb: int):
    # RLIMIT_AS caps memory usage and helps contain runaway programs.
    def _inner():
        try:
            import resource

            limit_bytes = memory_mb * 1024 * 1024
            resource.setrlimit(resource.RLIMIT_AS, (limit_bytes, limit_bytes))
        except Exception:
            # If resource limits cannot be set on this platform, timeout still protects runtime.
            return

    return _inner


def run_python_code(source_code: str, timeout_seconds: int, memory_mb: int) -> tuple[str, str, int, str | None]:
    with tempfile.TemporaryDirectory(prefix="code-exec-") as tmpdir:
        script_path = Path(tmpdir) / "main.py"
        script_path.write_text(source_code, encoding="utf-8")

        start = time.perf_counter()
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(script_path)],
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                cwd=tmpdir,
                preexec_fn=_python_preexec(memory_mb),
            )
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            status = "COMPLETED" if proc.returncode == 0 else "FAILED"
            error_message = None
            if proc.returncode != 0 and not proc.stderr:
                error_message = f"Interpreter exited with code {proc.returncode}"
            return status, proc.stdout, proc.stderr, elapsed_ms, error_message
        except subprocess.TimeoutExpired as ex:
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            return "TIMEOUT", ex.stdout or "", ex.stderr or "", elapsed_ms, "Execution timed out"


def _load_execution(db: Session, execution_id: str) -> Execution:
    execution = db.get(Execution, execution_id)
    if execution is None:
        raise ValueError(f"Execution {execution_id} not found")
    return execution


def execute_code_job(execution_id: str) -> None:
    db = SessionLocal()
    try:
        execution = _load_execution(db, execution_id)
        session = execution.session

        execution.status = "RUNNING"
        execution.started_at = utcnow()
        execution.attempt_count += 1
        db.commit()

        logger.info("Execution %s started", execution_id)

        language = session.language.lower()
        if language != "python":
            execution.status = "FAILED"
            execution.error_message = f"Unsupported language: {language}"
            execution.stderr = "Only python is enabled in this take-home implementation"
            execution.completed_at = utcnow()
            db.commit()
            logger.info("Execution %s failed due to unsupported language", execution_id)
            return

        status, stdout, stderr, elapsed_ms, error_message = run_python_code(
            session.source_code,
            timeout_seconds=settings.execution_timeout_seconds,
            memory_mb=settings.execution_memory_mb,
        )

        execution.status = status
        execution.stdout = stdout
        execution.stderr = stderr
        execution.execution_time_ms = elapsed_ms
        execution.error_message = error_message
        execution.completed_at = utcnow()
        db.commit()

        logger.info("Execution %s ended with status %s", execution_id, status)

    except Exception as ex:
        db.rollback()
        logger.exception("Worker crashed for execution %s", execution_id)
        try:
            execution = _load_execution(db, execution_id)
            execution.status = "FAILED"
            execution.error_message = f"Worker exception: {ex}"
            execution.completed_at = utcnow()
            db.commit()
        except Exception:
            logger.exception("Failed to persist worker crash state for execution %s", execution_id)
    finally:
        db.close()
