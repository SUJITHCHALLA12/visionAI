"""Brain tests. unittest-style so they run with `python -m unittest` AND pytest.
The model is a scripted fake: no network, no real accounts."""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
from unittest.mock import patch

from config import ConfigError, Settings
from core.contracts import ContractError, InboundMessage, Platform, ResponseStatus, ToolOutcome
from core.llm import (
    AnthropicMessagesClient, LLMToolCall, LLMTurn, OpenAICompatibleChatClient,
    OpenAIResponsesClient, create_llm_client,
)
from core.memory import ConversationStore
from core.message_router import MessageRouter, RateLimiter
from core.orchestrator import Orchestrator
from core.permissions import PolicyEngine, Risk
from core.tool_manager import ToolRegistry, ToolSpec, build_default_registry


class ScriptedLLM:
    def __init__(self, turns):
        self.turns, self.calls = list(turns), []

    async def generate(self, **kw):
        self.calls.append(kw)
        item = self.turns.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def text_turn(t):
    return LLMTurn(text=t)


def tool_turn(name, args, call_id="c1"):
    return LLMTurn(tool_calls=[LLMToolCall(call_id, name, json.dumps(args))])


def msg(text="hi", platform=Platform.TERMINAL, user="u1", mid=None, conv="default"):
    return InboundMessage(platform=platform, user_id=user, text=text, message_id=mid, conversation_id=conv)


class BrainCase(unittest.IsolatedAsyncioTestCase):
    def make(self, turns, registry=None, **settings_kw):
        self.settings = Settings(**settings_kw)
        self.store = ConversationStore(":memory:")
        self.llm = ScriptedLLM(turns)
        self.registry = registry or build_default_registry()
        orch = Orchestrator(self.llm, self.store, self.registry, PolicyEngine(), self.settings)
        self.router = MessageRouter(orch, self.store, self.settings)
        return self.router

    def tearDown(self):
        if hasattr(self, "store"):
            self.store.close()


class TestContracts(unittest.TestCase):
    def test_key_format_and_colon_rejected(self):
        self.assertEqual(msg(user="42", platform=Platform.TELEGRAM, conv="c9").conversation_key, "telegram:42:c9")
        with self.assertRaises(ContractError):
            msg(user="a:b")
        with self.assertRaises(ContractError):
            InboundMessage(platform=Platform.TERMINAL, user_id="u", text="   ")
        with self.assertRaises(ValueError):
            InboundMessage(platform="myspace", user_id="u", text="x")


class TestConfiguration(unittest.TestCase):
    def test_unsafe_numeric_settings_are_rejected(self):
        with self.assertRaises(ConfigError):
            Settings(history_messages=-1)
        with self.assertRaises(ConfigError):
            Settings(rate_limit_window_seconds=0)

    def test_missing_api_configuration_does_not_create_database(self):
        from main import build_brain

        with tempfile.TemporaryDirectory() as folder:
            db_path = Path(folder) / "should-not-exist.db"
            with self.assertRaises(ConfigError):
                build_brain(Settings(db_path=str(db_path)))
            self.assertFalse(db_path.exists())

    def test_provider_specific_environment_selection(self):
        with tempfile.TemporaryDirectory() as folder:
            missing_env = Path(folder) / "missing.env"
            with patch.dict("os.environ", {
                "LLM_PROVIDER": "groq",
                "GROQ_API_KEY": "groq-test-key",
                "GROQ_MODEL": "groq-test-model",
            }, clear=True):
                settings = Settings.from_env(str(missing_env))
        self.assertEqual(settings.llm_provider, "groq")
        self.assertEqual(settings.llm_api_key, "groq-test-key")
        self.assertEqual(settings.llm_model, "groq-test-model")

    def test_custom_compatible_provider_requires_a_base_url(self):
        with self.assertRaises(ConfigError):
            Settings(llm_provider="openai_compatible")

    def test_nvidia_selects_openai_compatible_adapter_and_endpoint(self):
        settings = Settings(llm_provider="nvidia", llm_api_key="nvidia-test", llm_model="nim-model")
        with patch("core.llm.OpenAICompatibleChatClient") as adapter:
            create_llm_client(settings)
        adapter.assert_called_once_with(settings, "https://integrate.api.nvidia.com/v1")


class TestOpenAIAdapter(unittest.IsolatedAsyncioTestCase):
    async def test_responses_api_request_and_tool_result_mapping(self):
        settings = Settings(llm_api_key="sk-test-only", llm_model="configured-model")
        adapter = OpenAIResponsesClient(settings)
        mock_create = AsyncMock(return_value=SimpleNamespace(
            output=[SimpleNamespace(
                type="function_call", call_id="call-1", name="get_current_time", arguments="{}",
            )],
            output_text="",
            id="response-1",
        ))
        adapter._client.responses.create = mock_create
        try:
            turn = await adapter.generate(
                instructions="instructions",
                input_items=[{"role": "user", "content": "time?"}],
                tools=[{"type": "function", "name": "get_current_time", "parameters": {"type": "object"}}],
            )
            request = mock_create.await_args.kwargs
            self.assertEqual(request["model"], "configured-model")
            self.assertEqual(request["instructions"], "instructions")
            self.assertEqual(request["tools"][0]["name"], "get_current_time")
            self.assertEqual(turn.tool_calls, [LLMToolCall("call-1", "get_current_time", "{}")])
        finally:
            await adapter._client.close()


class TestCompatibleProviderAdapters(unittest.IsolatedAsyncioTestCase):
    async def test_chat_completions_maps_tool_transcript(self):
        create = AsyncMock(return_value=SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(
            content=None,
            tool_calls=[SimpleNamespace(
                id="call-2", function=SimpleNamespace(name="get_current_time", arguments="{}"),
            )],
        ))]))
        client = SimpleNamespace(chat=SimpleNamespace(
            completions=SimpleNamespace(create=create),
        ))
        adapter = OpenAICompatibleChatClient(
            Settings(llm_provider="groq", llm_api_key="groq-test", llm_model="model-x"),
            "https://api.groq.com/openai/v1", client=client,
        )
        turn = await adapter.generate(
            instructions="system instructions",
            input_items=[
                {"role": "user", "content": "time?"},
                {"type": "function_call", "call_id": "call-1", "name": "read", "arguments": "{}"},
                {"type": "function_call_output", "call_id": "call-1", "output": json.dumps({"ok": True})},
            ],
            tools=[{"type": "function", "name": "get_current_time", "parameters": {"type": "object"}}],
        )
        request = create.await_args.kwargs
        self.assertEqual(request["messages"][0], {"role": "system", "content": "system instructions"})
        self.assertEqual(request["messages"][2]["tool_calls"][0]["id"], "call-1")
        self.assertEqual(request["messages"][3]["tool_call_id"], "call-1")
        self.assertEqual(request["tools"][0]["function"]["name"], "get_current_time")
        self.assertEqual(turn.tool_calls, [LLMToolCall("call-2", "get_current_time", "{}")])

    async def test_anthropic_messages_maps_tools_and_results(self):
        create = AsyncMock(return_value=SimpleNamespace(content=[
            SimpleNamespace(type="text", text="It is now."),
            SimpleNamespace(type="tool_use", id="call-2", name="get_current_time", input={}),
        ]))
        client = SimpleNamespace(messages=SimpleNamespace(create=create))
        adapter = AnthropicMessagesClient(
            Settings(llm_provider="anthropic", llm_api_key="anthropic-test", llm_model="claude-test"),
            client=client,
        )
        turn = await adapter.generate(
            instructions="system instructions",
            input_items=[
                {"role": "user", "content": "time?"},
                {"type": "function_call", "call_id": "call-1", "name": "read", "arguments": "{}"},
                {"type": "function_call_output", "call_id": "call-1", "output": json.dumps({"ok": True})},
            ],
            tools=[{"type": "function", "name": "get_current_time", "parameters": {"type": "object"}}],
        )
        request = create.await_args.kwargs
        self.assertEqual(request["model"], "claude-test")
        self.assertEqual(request["system"], "system instructions")
        self.assertEqual(request["max_tokens"], 1024)
        self.assertEqual(request["messages"][1]["content"][0]["type"], "tool_use")
        self.assertEqual(request["messages"][2]["content"][0]["tool_use_id"], "call-1")
        self.assertEqual(request["tools"][0]["input_schema"]["type"], "object")
        self.assertEqual(turn.text, "It is now.")
        self.assertEqual(turn.tool_calls, [LLMToolCall("call-2", "get_current_time", "{}")])


class TestStoreMigration(unittest.TestCase):
    def test_old_unscoped_dedup_records_do_not_block_conversations(self):
        with tempfile.TemporaryDirectory() as folder:
            path = f"{folder}/legacy.db"
            conn = sqlite3.connect(path)
            conn.execute("CREATE TABLE processed_events (platform TEXT, message_id TEXT, created_at REAL, PRIMARY KEY(platform, message_id))")
            conn.execute("INSERT INTO processed_events VALUES ('telegram', '42', 1)")
            conn.commit()
            conn.close()

            store = ConversationStore(path)
            try:
                self.assertTrue(store.claim_event("telegram", "telegram:alice:chat-a", "42"))
                self.assertFalse(store.claim_event("telegram", "telegram:alice:chat-a", "42"))
            finally:
                store.close()


class TestChat(BrainCase):
    async def test_reply_and_history_persist(self):
        r = self.make([text_turn("hello!"), text_turn("again")])
        a = await r.route(msg("hi"))
        self.assertEqual((a.status, a.text), (ResponseStatus.OK, "hello!"))
        await r.route(msg("second"))
        sent = self.llm.calls[1]["input_items"]
        self.assertEqual([m["content"] for m in sent], ["hi", "hello!", "second"])
        self.assertIn("VISION", self.llm.calls[0]["instructions"])

    async def test_isolation_between_users_and_platforms(self):
        r = self.make([text_turn("a")] * 4)
        await r.route(msg("secret-A", platform=Platform.TELEGRAM, user="42"))
        await r.route(msg("hello", platform=Platform.TELEGRAM, user="43"))       # other user
        await r.route(msg("hello", platform=Platform.INSTAGRAM, user="42"))      # same id, other platform
        await r.route(msg("hello", platform=Platform.TELEGRAM, user="42", conv="other"))  # other thread
        for call in self.llm.calls[1:]:
            self.assertEqual([m["content"] for m in call["input_items"]], ["hello"])

    async def test_history_is_bounded(self):
        r = self.make([text_turn("x")] * 6, history_messages=4)
        for i in range(5):
            await r.route(msg(f"m{i}"))
        self.assertLessEqual(len(self.llm.calls[-1]["input_items"]), 5)  # 4 history + new

    async def test_llm_failure_is_safe_and_not_persisted(self):
        r = self.make([RuntimeError("boom sk-secret"), text_turn("ok now")])
        bad = await r.route(msg("hi", mid="e1"))
        self.assertEqual(bad.status, ResponseStatus.ERROR)
        self.assertNotIn("boom", bad.text)
        self.assertNotIn("secret", bad.text)
        self.assertEqual(self.store.recent("terminal:u1:default", 10), [])
        retry = await r.route(msg("hi", mid="e1"))  # claim was released: provider retry works
        self.assertEqual(retry.status, ResponseStatus.OK)


class TestRouterProtections(BrainCase):
    async def test_input_limit_is_enforced_before_model_call(self):
        r = self.make([text_turn("unused")], max_input_chars=3)
        res = await r.route(msg("four"))
        self.assertEqual(res.status, ResponseStatus.DENIED)
        self.assertIn("too long", res.text)
        self.assertEqual(self.llm.calls, [])

    async def test_duplicate_event_skips_llm(self):
        r = self.make([text_turn("once")])
        first = await r.route(msg("hi", mid="evt-1"))
        dup = await r.route(msg("hi", mid="evt-1"))
        self.assertEqual(first.status, ResponseStatus.OK)
        self.assertEqual(dup.status, ResponseStatus.DUPLICATE)
        self.assertFalse(dup.should_deliver)
        self.assertEqual(len(self.llm.calls), 1)

    async def test_same_platform_event_id_is_scoped_to_conversation(self):
        r = self.make([text_turn("one"), text_turn("two")])
        first = await r.route(msg("a", platform=Platform.TELEGRAM, user="alice", mid="42", conv="chat-a"))
        second = await r.route(msg("b", platform=Platform.TELEGRAM, user="bob", mid="42", conv="chat-b"))
        self.assertEqual((first.status, second.status), (ResponseStatus.OK, ResponseStatus.OK))
        self.assertEqual(len(self.llm.calls), 2)

    async def test_rate_limit(self):
        r = self.make([text_turn("x")] * 5)
        r.limiter = RateLimiter(2, 60)
        s = [(await r.route(msg(f"m{i}"))).status for i in range(3)]
        self.assertEqual(s, [ResponseStatus.OK, ResponseStatus.OK, ResponseStatus.RATE_LIMITED])
        self.assertEqual(len(self.llm.calls), 2)


class TestTools(BrainCase):
    async def test_tool_round_trip(self):
        r = self.make([tool_turn("get_current_time", {}), text_turn("It is now.")])
        res = await r.route(msg("time?"))
        self.assertEqual(res.text, "It is now.")
        self.assertEqual(res.tool_calls[0].outcome, ToolOutcome.EXECUTED)
        second = self.llm.calls[1]
        call_item, output_item = second["input_items"][-2:]
        self.assertEqual((call_item["type"], call_item["call_id"]), ("function_call", "c1"))
        self.assertEqual((output_item["type"], output_item["call_id"]), ("function_call_output", "c1"))
        self.assertTrue(json.loads(output_item["output"])["ok"])
        self.assertEqual(self.llm.calls[0]["tools"][0]["name"], "get_current_time")

    async def test_unknown_tool_denied_and_bad_args_not_executed(self):
        ran = []

        async def handler(a):
            ran.append(a)
            return 1
        reg = build_default_registry()
        reg.register(ToolSpec("echo", "echo", {"type": "object", "properties": {"n": {"type": "integer"}},
                                               "required": ["n"], "additionalProperties": False}, handler))
        r = self.make([tool_turn("rm_rf", {}), tool_turn("echo", {"n": "x", "evil": 1}), text_turn("done")], registry=reg)
        res = await r.route(msg("go"))
        self.assertEqual([t.outcome for t in res.tool_calls], [ToolOutcome.DENIED, ToolOutcome.INVALID_ARGUMENTS])
        self.assertEqual(ran, [])

    async def test_failing_tool_reported_truthfully(self):
        async def boom(a):
            raise RuntimeError("api down sk-sensitive")
        reg = ToolRegistry()
        reg.register(ToolSpec("flaky", "x", {"type": "object", "properties": {}}, boom))
        r = self.make([tool_turn("flaky", {}), text_turn("It failed.")], registry=reg)
        res = await r.route(msg("go"))
        self.assertEqual(res.tool_calls[0].outcome, ToolOutcome.FAILED)
        out = json.loads(self.llm.calls[1]["input_items"][-1]["output"])
        self.assertFalse(out["ok"])
        self.assertEqual(out["error"], "RuntimeError")
        self.assertNotIn("sensitive", json.dumps(out))

    async def test_tool_round_limit(self):
        turns = [tool_turn("get_current_time", {}, call_id=f"c{i}") for i in range(10)]
        r = self.make(turns, max_tool_rounds=2)
        res = await r.route(msg("loop"))
        self.assertEqual(res.status, ResponseStatus.ERROR)
        self.assertEqual(len(self.llm.calls), 3)


class TestConfirmation(BrainCase):
    def sensitive_registry(self, ran):
        async def send(a):
            ran.append(a)
            return {"sent": True}
        reg = build_default_registry()
        reg.register(ToolSpec("send_message", "send", {"type": "object",
                              "properties": {"to": {"type": "string"}}, "required": ["to"],
                              "additionalProperties": False}, send, risk=Risk.SENSITIVE))
        return reg

    async def test_held_until_confirmed(self):
        ran = []
        r = self.make([tool_turn("send_message", {"to": "bob"})], registry=self.sensitive_registry(ran))
        held = await r.route(msg("send it"))
        self.assertEqual(held.status, ResponseStatus.CONFIRMATION_REQUIRED)
        self.assertEqual(ran, [])
        code = held.tool_calls[0].detail
        done = await r.route(msg(f"confirm {code.lower()}"))
        self.assertEqual(done.status, ResponseStatus.OK)
        self.assertEqual(ran, [{"to": "bob"}])
        self.assertEqual(len(self.llm.calls), 1)  # confirmation handled without the model
        again = await r.route(msg(f"CONFIRM {code}"))  # single use
        self.assertEqual(again.status, ResponseStatus.DENIED)
        self.assertEqual(ran, [{"to": "bob"}])

    async def test_other_conversation_cannot_confirm(self):
        ran = []
        r = self.make([tool_turn("send_message", {"to": "bob"})], registry=self.sensitive_registry(ran))
        held = await r.route(msg("send it", user="alice"))
        code = held.tool_calls[0].detail
        attempt = await r.route(msg(f"CONFIRM {code}", user="mallory"))
        self.assertEqual(attempt.status, ResponseStatus.DENIED)
        self.assertEqual(ran, [])

    async def test_cancel(self):
        ran = []
        r = self.make([tool_turn("send_message", {"to": "bob"})], registry=self.sensitive_registry(ran))
        held = await r.route(msg("send it"))
        code = held.tool_calls[0].detail
        res = await r.route(msg(f"CANCEL {code}"))
        self.assertIn("Cancelled", res.text)
        self.assertEqual(ran, [])

    async def test_audit_trail_has_no_message_content(self):
        r = self.make([text_turn("ok")])
        await r.route(msg("my private text"))
        events = self.store.audit_events("terminal:u1:default")
        self.assertTrue(events)
        self.assertNotIn("private", " ".join(d for _, d in events))


if __name__ == "__main__":
    unittest.main()
