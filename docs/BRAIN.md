# Vision brain — complete checklist

Brain phase (direct commits; apps phase switches to PR-per-commit).
Docs were sufficient — no regeneration needed.

## Done
- [x] Core orchestrator, council (5 roles), hybrid model router, budget cap
- [x] Layer-0 model-free fast path
- [x] Memory (profile/projects/notes, BM25 search), event log
- [x] Approval gates + kill switch, secrets vault, typed settings
- [x] Connectors: Files, Shell, GitHub (manifest + gated writes)
- [x] Engineering → Tester chain with test evidence
- [x] CLI (REPL + one-shot), OpenAI-compatible API server
- [x] Telegram interface (`vision/telegram_bot.py`): official Bot API,
      chat-id allowlist, /status /digest /kill /resume, headless gates
- [x] Voice (`vision/voice.py`): wake phrase + mishearings, double-clap,
      sleep state, edge-tts voice-out, idle/listening/speaking state
- [x] Dashboard API (`vision/dashboard.py`): status/digest/log/task/
      kill/resume/voice endpoints, optional bearer token, face page
- [x] Hardening (`vision/hardening.py`): daily digest, checksummed
      backup + verify, secret-leak self-audit
- [x] Runner: `python -m vision.interfaces telegram|dashboard|digest|backup|audit`
- [x] Tests: `tests/test_brain_slices.py` + existing suite in CI

## Needs Sujith (config, not code)
- [ ] Live model: free-tier key (Groq/Gemini) or local Ollama
- [ ] Telegram: bot token from BotFather + his chat id in
      `VISION_TELEGRAM_CHAT_IDS`
- [ ] edge-tts install for spoken replies; microphone adapter on his PC
- [ ] SSD / always-on decision (plan §10/§19)

## Next phase (PR per commit)
Website, Android, iOS, Windows, Mac apps in this repo, consuming the
dashboard API. WhatsApp official-API last; Instagram gated per plan §9.
