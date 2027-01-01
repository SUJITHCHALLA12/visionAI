"""Loopback-only CORS for the brain's HTTP faces.

The web app is served from a different local origin (any static
server port), so browsers need CORS headers to reach the brain API
and dashboard API. Only loopback origins are echoed back: a random
website must never be able to read or drive a personal brain that
happens to be listening on localhost.
"""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse

_LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


def loopback_origin(origin: str | None) -> str | None:
    """Return the origin if it is a loopback http(s) origin, else None."""
    if not origin:
        return None
    parsed = urlparse(origin)
    if parsed.scheme not in ("http", "https"):
        return None
    if (parsed.hostname or "") not in _LOOPBACK_HOSTS:
        return None
    return origin


def send_cors_headers(handler: BaseHTTPRequestHandler) -> None:
    """Echo a loopback Origin (if any) with the allowed methods/headers."""
    origin = loopback_origin(handler.headers.get("Origin"))
    if origin is None:
        return
    handler.send_header("Access-Control-Allow-Origin", origin)
    handler.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
    handler.send_header("Access-Control-Allow-Headers",
                        "Content-Type, Authorization")
    handler.send_header("Vary", "Origin")


def handle_preflight(handler: BaseHTTPRequestHandler) -> None:
    """Answer an OPTIONS preflight; non-loopback origins get no CORS."""
    handler.send_response(204)
    send_cors_headers(handler)
    handler.send_header("Content-Length", "0")
    handler.end_headers()
