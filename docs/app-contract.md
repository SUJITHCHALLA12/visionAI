# App contract

Base URL configurable per app, default `http://127.0.0.1:8000`.
- `GET /health` -> brain status
- `GET /v1/models` -> model list
- `POST /v1/chat/completions` `{model, messages:[{role,content}]}` -> reply
Apps never store provider keys. Approval-gated actions stay in brain.
