"""OpenAI-compatible API server — Vision's second front door.

The OpenJarvis pattern, in Vision's idiom: any tool that can speak to
an OpenAI endpoint can speak to Vision. Endpoints:

    GET  /health                brain status (same dict as the CLI's)
    GET  /v1/models             "vision" + every catalog/discovered model
    POST /v1/chat/completions   the last user message becomes a task for
                                the Core; stream=true answers with SSE

Built on the standard library only — Vision's one dependency stays the
OpenAI SDK. The server is headless by construction: it is created with
no approver, so the gates deny shell/outbound tool calls exactly as
they do for any unattended run. Bind stays on localhost unless the
owner explicitly chooses otherwise — this is a personal brain, not a
public service.
"""
from __future__ import annotations

import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from . import __version__
from .catalog import BUILTIN_MODELS
from .core import VisionCore
from .cors import handle_preflight, send_cors_headers
from .engines import discover_engines


def _models_payload(core: VisionCore) -> dict[str, Any]:
    names: list[str] = ["vision"]
    for spec in BUILTIN_MODELS:
        if spec.name not in names:
            names.append(spec.name)
    for engine in discover_engines(core.settings, core.router):
        for model in engine.models:
            if model not in names:
                names.append(model)
    return {
        "object": "list",
        "data": [{"id": name, "object": "model", "owned_by": "vision"}
                 for name in names],
    }


def _completion_payload(answer: str) -> dict[str, Any]:
    return {
        "id": f"chatcmpl-vision-{int(time.time())}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": "vision",
        "choices": [{
            "index": 0,
            "message": {"role": "assistant", "content": answer},
            "finish_reason": "stop",
        }],
        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
    }


def make_handler(core: VisionCore) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: Any) -> None:  # keep terminal clean
            pass

        def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            send_cors_headers(self)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self) -> None:  # noqa: N802 (stdlib naming)
            handle_preflight(self)

        def do_GET(self) -> None:  # noqa: N802 (stdlib naming)
            if self.path == "/health":
                self._send_json({"status": "ok", "version": __version__,
                                 **core.status()})
            elif self.path == "/v1/models":
                self._send_json(_models_payload(core))
            else:
                self._send_json({"error": {"message": "not found"}}, 404)

        def do_POST(self) -> None:  # noqa: N802 (stdlib naming)
            if self.path != "/v1/chat/completions":
                self._send_json({"error": {"message": "not found"}}, 404)
                return
            try:
                length = int(self.headers.get("Content-Length") or 0)
                request = json.loads(self.rfile.read(length) or b"{}")
            except (ValueError, json.JSONDecodeError):
                self._send_json({"error": {"message": "invalid JSON body"}}, 400)
                return
            task = ""
            for message in reversed(request.get("messages") or []):
                if message.get("role") == "user":
                    task = str(message.get("content") or "")
                    break
            if not task.strip():
                self._send_json(
                    {"error": {"message": "no user message in 'messages'"}}, 400)
                return
            answer = core.handle(task)
            payload = _completion_payload(answer)
            if request.get("stream"):
                self._send_sse(payload, answer)
            else:
                self._send_json(payload)

        def _send_sse(self, payload: dict[str, Any], answer: str) -> None:
            chunk: dict[str, Any] = {
                "id": payload["id"], "object": "chat.completion.chunk",
                "created": payload["created"], "model": "vision",
                "choices": [{"index": 0,
                             "delta": {"role": "assistant", "content": answer},
                             "finish_reason": None}],
            }
            finish = dict(chunk)
            finish["choices"] = [{"index": 0, "delta": {},
                                   "finish_reason": "stop"}]
            body = (f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
                    f"data: {json.dumps(finish, ensure_ascii=False)}\n\n"
                    "data: [DONE]\n\n").encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            send_cors_headers(self)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return Handler


def serve(core: VisionCore, host: str = "127.0.0.1", port: int = 8000) -> None:
    """Run the API server until Ctrl-C. Localhost by default — see the
    module docstring before binding anything wider."""
    server = ThreadingHTTPServer((host, port), make_handler(core))
    print(f"Vision API on http://{host}:{port} — /health · /v1/models · "
          f"/v1/chat/completions (Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
