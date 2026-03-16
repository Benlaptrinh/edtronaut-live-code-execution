from pydantic import BaseModel


class ExecutionResponse(BaseModel):
    execution_id: str
    status: str
    stdout: str | None = None
    stderr: str | None = None
    execution_time_ms: int | None = None
    error_message: str | None = None
