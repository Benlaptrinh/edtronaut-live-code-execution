# DESIGN.md - Live Code Execution & Management

## 1) End-to-End Request Flow

1. Client creates a coding session with preferred language/template.
2. Client autosaves code frequently via PATCH.
3. Client triggers run via `POST /code-sessions/{id}/run`.
4. API writes an `executions` row with status `QUEUED`.
5. API enqueues a background job in Redis (RQ) and returns immediately.
6. Worker pulls job, transitions state to `RUNNING`, executes code, stores outputs.
7. Worker finalizes to `COMPLETED` / `FAILED` / `TIMEOUT`.
8. Client polls `GET /executions/{execution_id}` for latest state and result.

## 2) Data Model

### `code_sessions`
- `id` (uuid)
- `language`
- `source_code`
- `status`
- `created_at`, `updated_at`

### `executions`
- `id` (uuid)
- `session_id` (FK -> code_sessions)
- `idempotency_key` (nullable)
- `rq_job_id`
- `status` (`QUEUED`/`RUNNING`/`COMPLETED`/`FAILED`/`TIMEOUT`)
- `stdout`, `stderr`, `error_message`
- `execution_time_ms`
- `queued_at`, `started_at`, `completed_at`
- `attempt_count`
- `created_at`, `updated_at`

## 3) Execution Lifecycle State Management

Normal path:
- `QUEUED -> RUNNING -> COMPLETED`

Error paths:
- `QUEUED -> RUNNING -> FAILED`
- `QUEUED -> RUNNING -> TIMEOUT`

All transitions are persisted with timestamps for observability.

## 4) Idempotency Handling

- `Idempotency-Key` header is optional on run requests.
- If provided and an execution exists for `(session_id, idempotency_key)`, API returns that existing execution instead of creating a duplicate.
- Unique DB constraint protects against duplicate writes in race conditions.

## 5) Failure Handling

- Worker retries transient failures via RQ `Retry`.
- Unhandled worker exceptions mark execution `FAILED` and persist `error_message`.
- Timeout path is explicit and mapped to `TIMEOUT` state.
- Potential extension: dead-letter queue for repeated failures.

## 6) Scalability Considerations

- API nodes are stateless and can scale horizontally.
- Queue decouples request handling from execution workload.
- Worker pool can scale horizontally by increasing worker replicas.
- Queue backlog can be monitored by queue depth, job age, and throughput.
- Bottlenecks:
  - Shared DB writes under very high throughput
  - Runtime availability for multi-language execution
  - Hot session abuse without stricter quota systems

## 7) Safety Controls

- Language allow-list (current: python only)
- Runtime timeout to block infinite loops
- Memory cap for subprocess execution
- Per-session runs/minute rate limiting to reduce abuse

## 8) Trade-offs

- Chose FastAPI + RQ for implementation speed and readable architecture.
- Used SQLite to keep assignment lightweight and easy to run with Docker.
- Used subprocess-based sandboxing as a conceptual minimal implementation; production should isolate execution with containers/VM sandboxes.
