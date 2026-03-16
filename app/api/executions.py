from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import Execution
from app.schemas.executions import ExecutionResponse

router = APIRouter(prefix="/executions", tags=["executions"])


@router.get("/{execution_id}", response_model=ExecutionResponse)
def get_execution(execution_id: str, db: Session = Depends(get_db)):
    execution = db.get(Execution, execution_id)
    if execution is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Execution not found")

    return ExecutionResponse(
        execution_id=execution.id,
        status=execution.status,
        stdout=execution.stdout,
        stderr=execution.stderr,
        execution_time_ms=execution.execution_time_ms,
        error_message=execution.error_message,
    )
