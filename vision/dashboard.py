"""Dashboard API — the brain's face data (plan Phase 5, API half).

The website/app surfaces (later, PR-per-commit phase) consume this;
the brain owns the data. Stdlib HTTP, localhost by default, optional
bearer token (VISION_DASHBOARD_TOKEN) required for anything beyond
/health when set. Headless gates still apply: task posts run through
the same Core, kill/resume are the only state-changing controls.
"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from .cors import handle_preflight, send_cors_headers
from .hardening import daily_digest
from .voice import WakeListener

_HTML = """<!doctype html><title>Vision</title>
<body style="font-family:system-ui;background:#0b1220;color:#e6edf3;padding:2rem">
<h1>Vision</h1><p id="state">loading…</p><pre id="digest"></pre>
<script>
fetch('/api/status').then(r=>r.json()).then(s=>{
 document.getElementById('state').textContent =
  `cloud ${s.cloud_available?'ready':'off'} · local ${s.local_available?'ready':'off'}`+
  ` · spend ₹${s.month_cost_inr}/₹${s.monthly_cap_inr} · killed=${s.killed}`+
  ` · voice=${s.voice_state}`;});
fetch('/api/digest').then(r=>r.text()).then(t=>{
 document.getElementById('digest').textContent=t;});
</script></body>"""


def make_dashboard_handler(core: Any, token: str = "",
                           voice: WakeListener | None = None) -> type[BaseHTTPRequestHandler]:
    listener = voice or WakeListener()

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args: Any) -> None:
            pass

        def _send(self, body: bytes, ctype: str, status: int = 200) -> None:
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            send_cors_headers(self)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _json(self, payload: Any, status: int = 200) -> None:
            self._send(json.dumps(payload, ensure_ascii=False).encode(),
                       "application/json", status)

        def _authorised(self) -> bool:
            if not token or self.path == "/health":
                return True
            return self.headers.get("Authorization") == f"Bearer {token}"

        def do_OPTIONS(self) -> None:  # noqa: N802
            handle_preflight(self)

        def do_GET(self) -> None:  # noqa: N802
            if not self._authorised():
                return self._json({"error": "unauthorised"}, 401)
            if self.path in ("/", "/dashboard"):
                self._send(_HTML.encode(), "text/html; charset=utf-8")
            elif self.path == "/health":
                self._json({"status": "ok"})
            elif self.path == "/api/status":
                self._json({**core.status(),
                            "voice_state": listener.state.value})
            elif self.path == "/api/digest":
                self._send(daily_digest(core.log.read_all()).encode(),
                           "text/plain; charset=utf-8")
            elif self.path.startswith("/api/log"):
                self._json(core.log.tail(50))
            elif self.path == "/api/memory/search":
                self._json({"error": "use ?q="}, 400)
            elif self.path.startswith("/api/memory/search?q="):
                q = self.path.split("q=", 1)[1]
                from urllib.parse import unquote
                self._json(core.memory.search(unquote(q)))
            else:
                self._json({"error": "not found"}, 404)

        def do_POST(self) -> None:  # noqa: N802
            if not self._authorised():
                return self._json({"error": "unauthorised"}, 401)
            length = int(self.headers.get("Content-Length") or 0)
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                return self._json({"error": "invalid JSON"}, 400)
            if self.path == "/api/task":
                task = str(body.get("task") or "").strip()
                if not task:
                    return self._json({"error": "task required"}, 400)
                self._json({"answer": core.handle(task)})
            elif self.path == "/api/kill":
                core.kill()
                self._json({"killed": True})
            elif self.path == "/api/resume":
                core.resume()
                self._json({"killed": False})
            elif self.path == "/api/voice":
                command = listener.feed(str(body.get("transcript") or ""))
                self._json({"state": listener.state.value,
                            "command": command,
                            "answer": core.handle(command) if command else None})
            else:
                self._json({"error": "not found"}, 404)

    return Handler


def serve_dashboard(core: Any, host: str = "127.0.0.1", port: int = 8100,
                    token: str = "") -> None:  # pragma: no cover
    server = ThreadingHTTPServer(
        (host, port), make_dashboard_handler(core, token))
    print(f"Vision dashboard on http://{host}:{port}/dashboard")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
