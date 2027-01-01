# App contract

One brain, many faces. Every app is a thin client; apps never store
provider keys and never bypass approval gates. Headless brain denies
gated shell/outbound/destructive actions by default.

## Brain API — `python -m vision --serve` (default `http://127.0.0.1:8000`)

Base URL is configurable per app; localhost by default.

- `GET /health` -> `{status, version, ...core status}`: `fake_model`,
  `cloud_available`, `local_available`, `cloud_model`, `local_model`,
  `engines`, `hardware`, `recommended_local_model`, `month_cost_inr`,
  `monthly_cap_inr`, `killed`, `connectors`,
  `github_token_configured`.
- `GET /v1/models` -> OpenAI-style `{object: "list", data: [{id, ...}]}`
  (`vision` first, then catalog/discovered models).
- `POST /v1/chat/completions` `{model, messages: [{role, content}]}` ->
  OpenAI-style completion; the last user message becomes the task.
  `stream: true` answers with SSE. Errors: `400 {error: {message}}`,
  `404 {error: {message}}`.

Unconfigured model (no key, no local server, not `--fake`):
`/health` reports `cloud_available: false, local_available: false`;
chat still answers Layer-0 commands and otherwise returns the
brain's plain "can't reach a model" message. Apps must surface this
state, never fake a reply.

## Dashboard API — `python -m vision.interfaces dashboard` (default `http://127.0.0.1:8100`)

Optional bearer auth: when `VISION_DASHBOARD_TOKEN` is set, every
route except `GET /health` needs `Authorization: Bearer <token>`
(`401 {error: "unauthorised"}` otherwise). Port via
`VISION_DASHBOARD_PORT`.

- `GET /health` -> `{status: "ok"}`
- `GET /api/status` -> core status + `voice_state`
- `GET /api/digest` -> today's digest, `text/plain`
- `GET /api/log` -> latest 50 events, JSON list of `{ts, kind, ...}`
- `GET /api/memory/search?q=...` -> memory hits
- `POST /api/task` `{task}` -> `{answer}`
- `POST /api/kill` / `POST /api/resume` -> `{killed: bool}`
- `POST /api/voice` `{transcript}` -> `{state, command, answer}`

Apps may treat the dashboard API as optional: chat/status work with
only the brain API; digest/log views show an unavailable state when
it is not running.

## CORS (web app)

Both APIs echo `Access-Control-Allow-Origin` only for loopback
origins (`127.0.0.1`, `localhost`, `::1`, any port, http/https) and
answer `OPTIONS` preflights for `GET, POST` with `Content-Type` and
`Authorization` headers. Non-loopback websites get no CORS headers,
so a random page cannot read or drive a localhost brain. Native
apps do not need CORS and are unaffected.
