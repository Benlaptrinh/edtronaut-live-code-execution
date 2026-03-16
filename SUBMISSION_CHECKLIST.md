# Submission Checklist (Edtronaut BE Internship)

## Deadline
- EoD Wednesday, March 18, 2026 (local timezone)

## A. Repository readiness
- [ ] Code is pushed to GitHub
- [ ] Repository visibility is Public OR access granted to `edtronaut@gmail.com`
- [ ] `README.md` exists and is complete
- [ ] `DESIGN.md` exists and is complete
- [ ] `Dockerfile` exists
- [ ] `docker-compose.yml` exists
- [ ] `.env.example` exists
- [ ] Tests pass locally (`pytest`)

## B. README quality gate
- [ ] Setup instructions are clear
- [ ] Architecture explanation/diagram included
- [ ] API docs include endpoints, payloads, responses
- [ ] Design trade-offs are explained
- [ ] "What I would improve with more time" section included

## C. Assignment technical gate
- [ ] `POST /code-sessions`
- [ ] `PATCH /code-sessions/{session_id}`
- [ ] `POST /code-sessions/{session_id}/run` returns immediately
- [ ] `GET /executions/{execution_id}`
- [ ] Execution states: QUEUED/RUNNING/COMPLETED/FAILED/TIMEOUT
- [ ] Queue + worker async execution
- [ ] Timeout, memory limit, language restriction
- [ ] Retry for transient failure
- [ ] Basic abuse protection (rate limit)
- [ ] Lifecycle logging + timestamps

## D. Presentation package (PDF 10-15 slides)
- [ ] Export slide deck as PDF
- [ ] Include architecture, flow, API, data model, reliability, scalability, trade-offs
- [ ] Mention assumptions and production gaps clearly

## E. Email submission
- [ ] Send to `hr@edtronaut.ai`
- [ ] CC `tram@edtronaut.ai`
- [ ] Include GitHub repo link
- [ ] Attach case study PDF
- [ ] Optional: include demo link (if deployed)
