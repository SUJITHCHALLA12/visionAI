"""Tests for the OpenJarvis-pattern additions: model catalog + hardware
recommendation, engine discovery, FTS5 memory search, and the
OpenAI-compatible API server. All offline, all through the fake model.
"""
import json
import sys
import tempfile
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from vision import catalog
from vision.config import Settings
from vision.core import VisionCore
from vision.engines import discover_engines, preferred_engine
from vision.memory import Memory
from vision.server import make_handler


def tmp_settings(**overrides) -> Settings:
    base = dict(data_dir=Path(tempfile.mkdtemp()))
    base.update(overrides)
    return Settings(**base)


class CatalogTest(unittest.TestCase):
    def test_small_gpu_gets_a_model_that_fits(self):
        hw = {"gpu_vram_gb": 4.0, "ram_gb": 16.0}
        spec = catalog.recommend_local(hw)
        self.assertIsNotNone(spec)
        self.assertLessEqual(spec.vram_gb, 4.0)

    def test_bigger_gpu_gets_the_largest_fitting_model(self):
        hw = {"gpu_vram_gb": 10.0, "ram_gb": 32.0}
        spec = catalog.recommend_local(hw)
        self.assertEqual(spec.name, "qwen2.5:14b")

    def test_configured_model_wins_when_it_fits(self):
        hw = {"gpu_vram_gb": 10.0, "ram_gb": 32.0}
        spec = catalog.recommend_local(hw, preferred="llama3.1:8b")
        self.assertEqual(spec.name, "llama3.1:8b")

    def test_unknown_hardware_recommends_nothing(self):
        self.assertIsNone(catalog.recommend_local({"gpu_vram_gb": None,
                                                   "ram_gb": None}))

    def test_catalog_specs_are_consistent(self):
        for spec in catalog.BUILTIN_MODELS:
            self.assertIn(spec.provider, ("cloud", "local"))
            self.assertGreater(spec.context_tokens, 0)
            if spec.provider == "local":
                self.assertGreater(spec.vram_gb, 0)


class EnginesTest(unittest.TestCase):
    def test_fake_mode_reports_the_demo_engine(self):
        settings = tmp_settings(fake_model=True)
        core = VisionCore(settings)
        engines = discover_engines(settings, core.router)
        self.assertEqual([e.name for e in engines], ["fake"])
        self.assertTrue(engines[0].healthy)
        self.assertEqual(preferred_engine(settings, core.router), "fake")


class MemorySearchTest(unittest.TestCase):
    def setUp(self):
        self.memory = Memory(Path(tempfile.mkdtemp()) / "memory.json")
        self.memory.remember("Fury wake word uses openWakeWord on device")
        self.memory.remember("Motionstack pricing has four motion tiers")
        self.memory.set_profile("goal", "found Cybernetic Labs")

    def test_search_finds_notes_by_keyword(self):
        hits = self.memory.search("openWakeWord")
        self.assertTrue(hits)
        self.assertEqual(hits[0]["kind"], "note")
        self.assertIn("openWakeWord", hits[0]["text"])

    def test_search_covers_profile_and_other_notes(self):
        self.assertTrue(self.memory.search("Cybernetic"))
        self.assertTrue(self.memory.search("pricing tiers"))

    def test_search_miss_returns_empty(self):
        self.assertEqual(self.memory.search("zzzqqq"), [])

    def test_search_sees_fresh_writes(self):
        self.memory.remember("a brand new fact about Zigbee radios")
        self.assertTrue(self.memory.search("Zigbee"))


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.core = VisionCore(tmp_settings(fake_model=True))
        self.server = ThreadingHTTPServer(("127.0.0.1", 0),
                                          make_handler(self.core))
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever,
                                       daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def _get(self, path):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}{path}", timeout=5) as resp:
            return resp.status, json.loads(resp.read())

    def _post(self, payload):
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/v1/chat/completions",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=5) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read())

    def test_health(self):
        status, body = self._get("/health")
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")
        self.assertTrue(body["fake_model"])

    def test_models_lists_vision(self):
        status, body = self._get("/v1/models")
        self.assertEqual(status, 200)
        ids = [m["id"] for m in body["data"]]
        self.assertIn("vision", ids)
        self.assertIn("gpt-4o-mini", ids)

    def test_chat_completion_round_trip(self):
        status, body = self._post(
            {"messages": [{"role": "user", "content": "hello vision"}]})
        self.assertEqual(status, 200)
        content = body["choices"][0]["message"]["content"]
        self.assertIsInstance(content, str)
        self.assertTrue(content)

    def test_chat_without_user_message_is_400(self):
        status, _ = self._post({"messages": [{"role": "system",
                                              "content": "x"}]})
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
