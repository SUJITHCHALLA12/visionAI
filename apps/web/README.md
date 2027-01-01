# Vision Web

Static client for the Vision brain — no build step, no dependencies,
no provider keys. Dark, keyboard-accessible, with loading / empty /
offline / error states throughout.

## Run

```bash
# 1. Brain API (chat + health + models) on http://127.0.0.1:8000
python -m vision --serve
#    No key / no local model yet? Demo mode still boots the UI:
python -m vision --fake --serve

# 2. Dashboard API (digest + event log) on http://127.0.0.1:8100
python -m vision.interfaces dashboard

# 3. Serve this folder (any static server, any local port)
python -m http.server 8080 --directory apps/web
# open http://127.0.0.1:8080
```

## Views

- **Chat** — `POST /v1/chat/completions` with recent history, retry on
  failure. Replies are rendered as text, never HTML.
- **Status** — `GET /health` + `GET /v1/models`: cloud/local/fake
  model state, kill switch, month spend vs cap, engines, connectors.
- **Digest** — `GET /api/digest` on the dashboard API.
- **Log** — `GET /api/log` on the dashboard API (latest events first).

Digest/Log degrade gracefully when the dashboard interface is not
running; Chat/Status only need the brain API.

## Configuration

Settings panel (top right): brain URL, dashboard URL, and the
optional dashboard token (`VISION_DASHBOARD_TOKEN`). URLs persist in
`localStorage` (`visionBase`, `visionDashBase`); the token is kept in
`sessionStorage` only and cleared with the tab. Defaults:
brain `http://127.0.0.1:8000`, dashboard `http://127.0.0.1:8100`.

## Unconfigured model

With no provider key and no local model, the app says so plainly and
never invents replies. Layer-0 commands (`help`, time/date,
`remember:` / `recall`) still answer; everything else returns the
brain's own "can't reach a model" message. Add a key to the brain's
`.env`/vault or start Ollama, then Refresh.

Contract: [docs/app-contract.md](../../docs/app-contract.md).
