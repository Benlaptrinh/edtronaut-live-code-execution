from pydantic import BaseModel, Field


class CreateCodeSessionRequest(BaseModel):
    language: str | None = None
    template_code: str | None = None


class UpdateCodeSessionRequest(BaseModel):
    language: str | None = None
    source_code: str = Field(min_length=0)


class CodeSessionResponse(BaseModel):
    session_id: str
    status: str


class RunCodeResponse(BaseModel):
    execution_id: str
    status: str
