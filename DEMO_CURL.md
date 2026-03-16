# Demo Script (cURL)

Base URL:
```bash
BASE_URL=http://localhost:8000
```

## 1) Create session
```bash
SESSION_ID=$(curl -s -X POST "$BASE_URL/code-sessions" \
  -H "Content-Type: application/json" \
  -d '{"language":"python","template_code":"print(\"Hello Edtronaut\")"}' | jq -r .session_id)

echo "$SESSION_ID"
```

## 2) Autosave code
```bash
curl -s -X PATCH "$BASE_URL/code-sessions/$SESSION_ID" \
  -H "Content-Type: application/json" \
  -d '{"language":"python","source_code":"print(\"Hello from live coding\")"}' | jq
```

## 3) Run code async
```bash
EXECUTION_ID=$(curl -s -X POST "$BASE_URL/code-sessions/$SESSION_ID/run" \
  -H "Idempotency-Key: demo-run-001" | jq -r .execution_id)

echo "$EXECUTION_ID"
```

## 4) Poll result
```bash
curl -s "$BASE_URL/executions/$EXECUTION_ID" | jq
```

## Timeout demo
```bash
curl -s -X PATCH "$BASE_URL/code-sessions/$SESSION_ID" \
  -H "Content-Type: application/json" \
  -d '{"language":"python","source_code":"while True:\n    pass"}' | jq

EXEC_TIMEOUT=$(curl -s -X POST "$BASE_URL/code-sessions/$SESSION_ID/run" | jq -r .execution_id)
sleep 2
curl -s "$BASE_URL/executions/$EXEC_TIMEOUT" | jq
```
