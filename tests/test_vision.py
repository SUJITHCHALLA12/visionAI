"""Offline test-suite for the Vision brain. Run: python -m unittest discover tests -v

No test needs a network, an API key or a model server: the council,
memory, gates and budget are exercised directly, and the Core is driven
through its built-in fake model.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from vision.config import Settings
from vision.core import VisionCore
from vision.council import choose_role
from vision.eventlog import EventLog
from vision.gates import Action, Gate
from vision.memory import Memory
from vision.tools import ToolRunner


def tmp_settings(**overrides) -> Settings:
    base = dict(data_dir=Path(tempfile.mkdtemp()))
    base.update(overrides)
    return Settings(**base)


class MemoryTest(unittest.TestCase):
    def test_remember_recall_and_persistence(self):
        settings = tmp_settings()
        mem = Memory(settings.memory_path)
        mem.set_profile("name", "Sujith")
        mem.remember("DMGT external exam is on 16 Nov", tags=["exam"])
        hits = mem.recall("when is the exam")
        self.assertTrue(any("DMGT" in h["text"] for h in hits))
        # a fresh instance over the same file sees the same brain
        mem2 = Memory(settings.memory_path)
        self.assertEqual(mem2.get_profile("name"), "Sujith")
        self.assertTrue(mem2.recall("exam"))


class RoutingTest(unittest.TestCase):
    def test_each_sub_ai_wins_its_own_phrasing(self):
        cases = {
            "build a python script to rename files": "engineering",
            "scan my repo for vulnerabilities and loopholes": "security",
            "draft a reply to this instagram dm": "personal",
            "design a login screen ui with a dark theme": "design",
            "test whether the checkout flow works": "tester",
        }
        for task, expected in cases.items():
            self.assertEqual(choose_role(task), expected, task)


class GateTest(unittest.TestCase):
    def test_reads_free_shell_asks_kill_blocks(self):
        gate = Gate(ask=lambda action, desc: False)
        self.assertTrue(gate.check(Action.READ, "read"))
        self.assertTrue(gate.check(Action.LOCAL_WRITE, "write"))
        self.assertFalse(gate.check(Action.SHELL, "ls"))  # asked, denied
        gate2 = Gate(ask=lambda action, desc: True)
        self.assertTrue(gate2.check(Action.SHELL, "ls"))  # asked, allowed
        gate2.kill()
        self.assertFalse(gate2.check(Action.LOCAL_WRITE, "write"))
        self.assertTrue(gate2.check(Action.READ, "read"))  # reads survive the kill switch


class CoreFakeTest(unittest.TestCase):
    def test_plain_answer_and_logging(self):
        core = VisionCore(tmp_settings(fake_model=True))
        answer = core.handle("hello vision")
        self.assertIn("Demo mode", answer)
        kinds = [e["kind"] for e in core.log.read_all()]
        self.assertIn("task_done", kinds)

    def test_tool_loop_remembers(self):
        core = VisionCore(tmp_settings(fake_model=True))
        answer = core.handle("remember: my DMGT exam is on 16 Nov")
        self.assertTrue(answer)
        hits = core.memory.recall("DMGT exam")
        self.assertTrue(hits)
        tool_events = [e for e in core.log.read_all() if e["kind"] == "tool_call"]
        self.assertTrue(tool_events and tool_events[0]["allowed"])


class BudgetTest(unittest.TestCase):
    def test_cap_pauses_cloud_work(self):
        settings = tmp_settings(fake_model=False, openai_api_key="",
                                local_base_url="http://127.0.0.1:9/v1",
                                monthly_cap_inr=1)
        log = EventLog(settings.log_path)
        log.write("model_call", provider="cloud", model="gpt-4o-mini", cost_inr=5.0)
        core = VisionCore(settings)
        answer = core.handle("write me a poem")
        self.assertIn("cap", answer.lower())


class SandboxTest(unittest.TestCase):
    def test_escape_is_refused(self):
        settings = tmp_settings()
        runner = ToolRunner(settings, Memory(settings.memory_path))
        out = runner.run("write_file", {"name": "../evil.txt", "content": "x"})
        self.assertIn("escapes the sandbox", out)
        self.assertFalse((settings.data_dir / "evil.txt").exists())


if __name__ == "__main__":
    unittest.main()
