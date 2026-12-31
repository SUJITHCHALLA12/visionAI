import json
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from vision.dashboard import make_dashboard_handler
from vision.hardening import backup_brain, daily_digest, self_audit, verify_backup
from vision.telegram_bot import TelegramBot, TelegramError, parse_chat_ids
from vision.voice import VoiceState, WakeListener, speak


class FakeLog:
    def __init__(self):
        self.events = []

    def write(self, kind, **data):
        self.events.append({"kind": kind, **data})

    def read_all(self):
        return [{"ts": "2027-01-01T00:00:00", "kind": "task", "role": "engineering"},
                {"ts": "2027-01-01T00:01:00", "kind": "model_call", "cost_inr": 1.5}]

    def tail(self, n):
        return self.read_all()[-n:]


class FakeCore:
    def __init__(self):
        self.log = FakeLog()
        self.killed = False

    def handle(self, task):
        return f"done: {task}"

    def kill(self):
        self.killed = True

    def resume(self):
        self.killed = False

    def status(self):
        return {"cloud_available": True, "local_available": False,
                "month_cost_inr": 1.5, "monthly_cap_inr": 500,
                "killed": self.killed}


def make_bot(core=None):
    sent = []

    def http(url, payload):
        sent.append((url, payload))
        return {"ok": True, "result": []}

    return TelegramBot(core or FakeCore(), "tok", {42}, http=http), sent


def test_telegram_allowlist_and_commands():
    core = FakeCore()
    bot, sent = make_bot(core)
    assert not bot.handle_update({"message": {"chat": {"id": 7}, "text": "hi"}})
    assert sent == []
    assert bot.handle_update({"message": {"chat": {"id": 42}, "text": "build x"}})
    assert "done: build x" in sent[-1][1]["text"]
    bot.handle_update({"message": {"chat": {"id": 42}, "text": "/kill"}})
    assert core.killed
    bot.handle_update({"message": {"chat": {"id": 42}, "text": "/digest"}})
    assert "Vision digest" in sent[-1][1]["text"]


def test_telegram_refuses_open_bot():
    try:
        TelegramBot(FakeCore(), "tok", set())
        raise AssertionError("should refuse")
    except TelegramError:
        pass
    assert parse_chat_ids("1, 2;3") == {1, 2, 3}


def test_voice_wake_sleep_clap():
    listener = WakeListener()
    assert listener.feed("random talk") is None
    assert listener.feed("hey fishing what time is it") == "what time is it"
    assert listener.state is VoiceState.LISTENING
    assert listener.feed("do the thing") == "do the thing"
    assert listener.feed("go to sleep") is None
    assert listener.state is VoiceState.IDLE
    listener.double_clap()
    assert listener.state is VoiceState.LISTENING


def test_speak_without_edge_tts_is_noop():
    result = speak("hello")
    assert "spoken" in result and "detail" in result


def test_digest_backup_audit(tmp_path):
    digest = daily_digest(FakeCore().log.read_all(), day="2027-01-01")
    assert "1 tasks" in digest and "₹1.50" in digest
    data = tmp_path / "data"
    data.mkdir()
    (data / "memory.json").write_text("{}")
    (data / "events.jsonl").write_text("{}\n")
    out = backup_brain(data, tmp_path / "backups")
    assert verify_backup(Path(out["path"]))
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "x.py").write_text("KEY = 'sk-" + "a" * 30 + "'")
    findings = self_audit(repo)
    assert findings and findings[0]["severity"] == "critical"
    (repo / "x.py").write_text("KEY = None")
    assert self_audit(repo) == []


def test_dashboard_api():
    core = FakeCore()
    server = ThreadingHTTPServer(("127.0.0.1", 0),
                                  make_dashboard_handler(core, token="s3cret"))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        assert json.loads(urllib.request.urlopen(base + "/health").read())["status"] == "ok"
        try:
            urllib.request.urlopen(base + "/api/status")
            raise AssertionError("should 401")
        except urllib.error.HTTPError as exc:
            assert exc.code == 401
        req = urllib.request.Request(base + "/api/task", method="POST",
                                     data=json.dumps({"task": "hi"}).encode(),
                                     headers={"Authorization": "Bearer s3cret",
                                              "Content-Type": "application/json"})
        assert json.loads(urllib.request.urlopen(req).read())["answer"] == "done: hi"
        req = urllib.request.Request(base + "/api/voice", method="POST",
                                     data=json.dumps({"transcript": "hey vision status"}).encode(),
                                     headers={"Authorization": "Bearer s3cret",
                                              "Content-Type": "application/json"})
        payload = json.loads(urllib.request.urlopen(req).read())
        assert payload["state"] == "listening" and payload["command"] == "status"
    finally:
        server.shutdown()
