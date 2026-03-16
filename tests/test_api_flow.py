import os

# Keep tests fast and deterministic.
os.environ.setdefault("RQ_ASYNC", "false")
os.environ.setdefault("EXECUTION_TIMEOUT_SECONDS", "1")

from fastapi.testclient import TestClient

from app.api import code_sessions as code_sessions_api
from app.core.database import Base, engine
from app.main import app
from app.services.execution_worker import execute_code_job


class _DummyJob:
    id = "job-test"


class _DummyQueue:
    def enqueue(self, *_args, **_kwargs):
        return _DummyJob()


client = TestClient(app)


def _no_rate_limit(*_args, **_kwargs):
    return None


def setup_function() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)



def test_create_update_run_and_get_execution(monkeypatch):
    monkeypatch.setattr(code_sessions_api, "get_queue", lambda: _DummyQueue())
    monkeypatch.setattr(code_sessions_api, "enforce_run_rate_limit", _no_rate_limit)
    monkeypatch.setattr(code_sessions_api, "get_redis_connection", lambda: None)

    create_res = client.post("/code-sessions", json={"language": "python"})
    assert create_res.status_code == 201
    session_id = create_res.json()["session_id"]

    update_res = client.patch(
        f"/code-sessions/{session_id}",
        json={"language": "python", "source_code": "print('Hello from test')"},
    )
    assert update_res.status_code == 200

    run_res = client.post(f"/code-sessions/{session_id}/run", headers={"Idempotency-Key": "test-key-1"})
    assert run_res.status_code == 202
    execution_id = run_res.json()["execution_id"]
    assert run_res.json()["status"] == "QUEUED"

    execute_code_job(execution_id)

    result_res = client.get(f"/executions/{execution_id}")
    assert result_res.status_code == 200
    payload = result_res.json()
    assert payload["status"] == "COMPLETED"
    assert payload["stdout"].strip() == "Hello from test"


def test_timeout_execution(monkeypatch):
    monkeypatch.setattr(code_sessions_api, "get_queue", lambda: _DummyQueue())
    monkeypatch.setattr(code_sessions_api, "enforce_run_rate_limit", _no_rate_limit)
    monkeypatch.setattr(code_sessions_api, "get_redis_connection", lambda: None)

    create_res = client.post("/code-sessions", json={"language": "python"})
    session_id = create_res.json()["session_id"]

    client.patch(
        f"/code-sessions/{session_id}",
        json={"language": "python", "source_code": "while True:\n    pass"},
    )

    run_res = client.post(f"/code-sessions/{session_id}/run")
    execution_id = run_res.json()["execution_id"]

    execute_code_job(execution_id)

    result_res = client.get(f"/executions/{execution_id}")
    payload = result_res.json()
    assert payload["status"] == "TIMEOUT"
