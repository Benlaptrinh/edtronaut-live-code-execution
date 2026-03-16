# Case Study Deck Content (12 slides)

## Slide 1 - Title
**Live Code Execution & Management Backend**  
SWE Intern - Backend Take-home Assignment  
Candidate: [Your Name]

## Slide 2 - Problem Context
- Edtronaut Job Simulation needs real coding experience for technical roles.
- Current text/file response flow is not enough for coding tasks.
- Need backend feature to write, save, run, and return results inside simulation.

## Slide 3 - Goals and Scope
- Build backend for live coding session + code execution.
- Must support async run and result polling.
- Must include safety controls and clear execution lifecycle.
- Out of scope: frontend UI, ML grading, full production orchestration.

## Slide 4 - Requirements Mapping
- `POST /code-sessions` -> create session
- `PATCH /code-sessions/{id}` -> autosave
- `POST /code-sessions/{id}/run` -> queue run request
- `GET /executions/{id}` -> poll status/result
- Statuses: QUEUED, RUNNING, COMPLETED, FAILED, TIMEOUT

## Slide 5 - Proposed Architecture
- API: FastAPI
- Queue: Redis + RQ
- Worker: background execution worker
- Storage: SQLite (sessions + executions + lifecycle timestamps)
- Async flow prevents API blocking under load spikes.

## Slide 6 - Data Model
**code_sessions**
- id, language, source_code, status, created_at, updated_at

**executions**
- id, session_id, idempotency_key, rq_job_id, status
- stdout, stderr, error_message, execution_time_ms
- queued_at, started_at, completed_at, attempt_count

## Slide 7 - End-to-End Flow
1. Create session (with template code).
2. Client autosaves code while editing.
3. User clicks Run -> API writes execution row as QUEUED.
4. API enqueues worker job and returns execution_id immediately.
5. Worker picks job -> RUNNING -> COMPLETED/FAILED/TIMEOUT.
6. Client polls execution endpoint for results.

## Slide 8 - Safety & Abuse Protection
- Timeout limit for infinite loops.
- Memory limit for resource abuse.
- Language allow-list (Python in this version).
- Per-session run rate limit to prevent repeated abuse.
- Isolated execution directory per run.

## Slide 9 - Reliability Design
- Queue-based async processing.
- Retry strategy for transient worker failures.
- Idempotency key to avoid duplicate run creation.
- Execution lifecycle logging and timestamps for observability.

## Slide 10 - Scalability Considerations
- Scale API instances horizontally (stateless).
- Scale workers horizontally by increasing replicas.
- Queue absorbs bursts and smooths execution load.
- Known bottlenecks: shared DB writes, queue backlog, runtime limits.

## Slide 11 - Trade-offs and Gaps
- Optimized for clarity/speed in take-home scope.
- SQLite chosen for simplicity; PostgreSQL recommended for production.
- Subprocess sandbox is minimal; stronger isolation needed in production.
- Current push model is polling; can improve with WebSockets.

## Slide 12 - Demo Summary & Next Steps
- Demo flow: create session -> autosave -> run async -> poll result.
- Completed core requirements + bonus tests.
- Next: container-level sandboxing, richer quotas, DLQ, metrics/tracing.
