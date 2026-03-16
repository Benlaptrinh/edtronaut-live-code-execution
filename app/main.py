from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.code_sessions import router as code_sessions_router
from app.api.executions import router as executions_router
from app.core.config import get_settings
from app.core.database import Base, engine
from app.core.logging import setup_logging

settings = get_settings()
setup_logging()

@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(code_sessions_router)
app.include_router(executions_router)
