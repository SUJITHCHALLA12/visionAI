"""Web app contract tests: loopback-only CORS on both brain HTTP
faces, dashboard auth still enforced, and the static web client
stays wired to the documented endpoints without innerHTML."""
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from vision.config import Settings
from vision.core import VisionCore
from vision.cors import loopback_origin
from vision.dashboard import make_dashboard_handler
from vision.server import make_handler

ROOT = Path(__file__).resolve().parent.parent
LOOPBACK = "http://127.0.0.1:8080"
EVIL = "https://evil.example"


def serve(handler) -> tuple[ThreadingHTTPServer, str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def request(url: str, method: str = "GET", headers: dict | None = None,
            data: bytes | None = None):
    req = urllib.request.Request(url, method=method, data=data,
                                 headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, err.headers, err.read()


class LoopbackOriginTest(unittest.TestCase):
    def test_loopback_origins_allowed(self):
        for origin in ("http://127.0.0.1:8080", "http://localhost:3000",
                       "https://localhost", "http://[::1]:9000"):
            self.assertEqual(loopback_origin(origin), origin)

    def test_other_origins_rejected(self):
        for origin in (None, "", "null", EVIL, "http://127.0.0.1.evil.example",
                       "file://", "http://192.168.1.5:8080"):
            self.assertIsNone(loopback_origin(origin))


class BrainCorsTest(unittest.TestCase):
    def setUp(self):
        core = VisionCore(Settings(data_dir=Path(tempfile.mkdtemp()),
                                   fake_model=True))
        self.server, self.base = serve(make_handler(core))

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def test_health_echoes_loopback_origin(self):
        status, headers, body = request(self.base + "/health",
                                        headers={"Origin": LOOPBACK})
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), LOOPBACK)
        self.assertTrue(json.loads(body)["fake_model"])

    def test_health_no_cors_for_remote_origin(self):
        status, headers, _ = request(self.base + "/health",
                                     headers={"Origin": EVIL})
        self.assertEqual(status, 200)  # non-browser clients unaffected
        self.assertIsNone(headers.get("Access-Control-Allow-Origin"))

    def test_preflight_for_chat_post(self):
        status, headers, _ = request(
            self.base + "/v1/chat/completions", method="OPTIONS",
            headers={"Origin": LOOPBACK,
                     "Access-Control-Request-Method": "POST"})
        self.assertEqual(status, 204)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), LOOPBACK)
        self.assertIn("POST", headers.get("Access-Control-Allow-Methods"))
        self.assertIn("Content-Type",
                      headers.get("Access-Control-Allow-Headers"))

    def test_preflight_denied_for_remote_origin(self):
        status, headers, _ = request(
            self.base + "/v1/chat/completions", method="OPTIONS",
            headers={"Origin": EVIL,
                     "Access-Control-Request-Method": "POST"})
        self.assertEqual(status, 204)
        self.assertIsNone(headers.get("Access-Control-Allow-Origin"))


class DashboardCorsTest(unittest.TestCase):
    def setUp(self):
        core = VisionCore(Settings(data_dir=Path(tempfile.mkdtemp()),
                                   fake_model=True))
        self.server, self.base = serve(
            make_dashboard_handler(core, token="test-token"))

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def test_preflight_bypasses_auth_but_not_origin_check(self):
        status, headers, _ = request(
            self.base + "/api/digest", method="OPTIONS",
            headers={"Origin": LOOPBACK,
                     "Access-Control-Request-Method": "GET"})
        self.assertEqual(status, 204)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), LOOPBACK)
        self.assertIn("Authorization",
                      headers.get("Access-Control-Allow-Headers"))

    def test_digest_still_requires_token(self):
        status, headers, _ = request(self.base + "/api/digest",
                                     headers={"Origin": LOOPBACK})
        self.assertEqual(status, 401)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), LOOPBACK)

    def test_digest_and_log_with_token(self):
        auth = {"Origin": LOOPBACK, "Authorization": "Bearer test-token"}
        status, _, body = request(self.base + "/api/digest", headers=auth)
        self.assertEqual(status, 200)
        self.assertIn("Vision digest", body.decode())
        status, _, body = request(self.base + "/api/log", headers=auth)
        self.assertEqual(status, 200)
        self.assertIsInstance(json.loads(body), list)


class WebClientStaticTest(unittest.TestCase):
    def test_client_wired_to_contract_without_innerhtml(self):
        app_js = (ROOT / "apps/web/app.js").read_text()
        for endpoint in ("/health", "/v1/models", "/v1/chat/completions",
                         "/api/digest", "/api/log"):
            self.assertIn(endpoint, app_js)
        self.assertNotIn(".innerHTML", app_js)
        self.assertIn("textContent", app_js)

    def test_index_has_accessible_views(self):
        index = (ROOT / "apps/web/index.html").read_text()
        for marker in ('role="tablist"', 'aria-live="polite"',
                       'id="panel-chat"', 'id="panel-status"',
                       'id="panel-digest"', 'id="panel-log"'):
            self.assertIn(marker, index)


if __name__ == "__main__":
    unittest.main()
