# Edtronaut Live Code Execution Backend (Take-home)

This repository implements a backend-only solution for the **SWE Intern - Backend** take-home assignment.

It supports:
- Live coding session creation
- Frequent autosave updates
- Asynchronous code execution via queue + worker
- Execution status polling
- Basic safety controls (timeout, memory cap, language restriction, run abuse limit)

## 1) Architecture Overview

```mermaid
flowchart LR
  A["Client"] -->|"POST /code-sessions"| B["FastAPI API"]
  A -->|"PATCH /code-sessions/{id}"| B
  A -->|"POST /code-sessions/{id}/run"| B
  B -->|"Persist session + execution"| C["SQLite"]
  B -->|"Enqueue job"| D["Redis / RQ"]
  E["RQ Worker"] -->|"Dequeue + run code"| D
  E -->|"Update lifecycle + outputs"| C
  A -->|"GET /executions/{id}"| B
```

## 2) Tech Choices

- **API framework**: FastAPI
- **Queue / Worker**: Redis + RQ
- **Data store**: SQLite (execution metadata, sessions, lifecycle)
- **Execution runtime**: Python subprocess with timeout + memory limit
- **Containerization**: Docker + docker-compose

## 3) Quick Start

### Option A: Docker (recommended)

```bash
docker compose up --build
```

API: `http://localhost:8000`

### Option B: Local Python

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env
mkdir -p data
uvicorn app.main:app --reload
# in another terminal
python worker.py
```

## 4) API Documentation

### 4.1 Create Session

`POST /code-sessions`

Request:
```json
{
  "language": "python",
  "template_code": "print('Hello World')"
}
```

Response:
```json
{
  "session_id": "uuid",
  "status": "ACTIVE"
}
```

### 4.2 Autosave Session

`PATCH /code-sessions/{session_id}`

Request:
```json
{
  "language": "python",
  "source_code": "print('Hello World')"
}
```

Response:
```json
{
  "session_id": "uuid",
  "status": "ACTIVE"
}
```

### 4.3 Run Code (Async)

`POST /code-sessions/{session_id}/run`

Optional header: `Idempotency-Key: <key>`

Response:
```json
{
  "execution_id": "uuid",
  "status": "QUEUED"
}
```

### 4.4 Poll Execution Result

`GET /executions/{execution_id}`

States:
- `QUEUED`
- `RUNNING`
- `COMPLETED`
- `FAILED`
- `TIMEOUT`

Example completed response:
```json
{
  "execution_id": "uuid",
  "status": "COMPLETED",
  "stdout": "Hello World\n",
  "stderr": "",
  "execution_time_ms": 120,
  "error_message": null
}
```

## 5) Safety / Reliability Controls

- Time limit (`EXECUTION_TIMEOUT_SECONDS`)
- Memory limit (`EXECUTION_MEMORY_MB`)
- Language allow-list (`SUPPORTED_LANGUAGES`)
- Session run rate limit (`RUN_RATE_LIMIT_PER_MINUTE`)
- Async queue-based execution to avoid API blocking
- Retry for transient worker failures (`JOB_MAX_RETRIES`)
- Lifecycle logging and timestamp persistence

## 6) Project Structure

```text
app/
  api/
    code_sessions.py
    executions.py
  core/
    config.py
    database.py
    logging.py
  models/
    models.py
  schemas/
    code_sessions.py
    executions.py
  services/
    queue.py
    rate_limit.py
    execution_worker.py
worker.py
tests/
  test_api_flow.py
```

## 7) Tests (Bonus)

```bash
pip install -e ".[dev]"
pytest
```

Test coverage includes:
- Session create/update + run flow
- Execution completion output
- Timeout behavior

## 8) Design Decisions & Trade-offs

- Optimized for **clarity + reliability** over multi-language complexity.
- Implemented real async queue flow, but execution sandbox is still simplified (subprocess + limits).
- Used SQLite for quick portability in take-home scope; production should move to PostgreSQL.
- Current abuse control is per-session run/minute; production should add per-user/IP quotas.

## 9) If More Time

- Stronger sandboxing (container/nsjail/firecracker)
- Multi-language runtime pool
- Dead-letter queue and richer retry strategy
- WebSocket push for execution updates
- Better observability (metrics/tracing dashboards)
