# Phone agents deep-dive — ClosePaw, Mika, Open-AutoGLM (researched 2026-11-12)

Read from the projects' own repos/READMEs at Sujith's request: how each one's "brain" works, its working process, and what Vision can take from each. Nothing here was run on a device.

**Correction to the earlier shortlist:** the ClosePaw repo linked before (wyhzzqq/closepaw) is a *fork*. Upstream is **imoonkey/closepaw** (its own build instructions point there).

---

## 1. ClosePaw — upstream: https://github.com/imoonkey/closepaw

**Shape:** a complete agent *harness that lives on the phone* (Kotlin, Apache-2.0, min Android 12 / API 31, target 36). No PC in the loop, no server of theirs — the phone is both brain-host and hands, working on the real, signed-in apps.

### The brain
- **Loop:** ReAct turn engine, on-device, no external orchestrator.
- **Tools:** primitive toolset — `mobile_action` (tap/type/swipe/scroll), `open_app`, `system_button`; working-memory tools `todo` + `scratchpad` for long tasks; `delegate_task` spins off **subagents** for long-range work with a clean summary handoff; `remember_experience` writes long-term memory.
- **Memory:** markdown files at three scopes — user / device / per-app — appended by the agent (preliminary).
- **Skills (two kinds, preliminary):** (a) *agent-skills* in agentskills.io format, loaded on demand; (b) *app-skills* — ClosePaw's own design: a per-app `SKILL.md` that teaches the agent how to operate that specific app, auto-loaded when the app is in the foreground.
- **Power tools:** `shell` (toybox file commands), `termux_shell` (full Linux: python/git/curl via Termux), `browser_script` (JS automation in real Chrome via DevTools Protocol — loops/retries inside one call).
- **Perception:** accessibility tree by default; screenshots optional (screenshot/hybrid modes). Screens with `FLAG_SECURE` are invisible to it by design.
- **Model layer:** OpenAI-compatible API is the contract — OpenAI / OpenRouter first-class, ChatGPT/Codex OAuth sign-in built in, any other OpenAI-compatible endpoint via an "Other" slot. On-device inference path exists in code (Liquid AI Leap SDK) but is not exposed — the authors say local models are still too slow for a multi-turn agent loop.
- **Self-improvement:** an eval loop (`eval/`, AndroidWorld tasks) that analyses failures and proposes prompt/tool/skill fixes, then re-runs (`/cog-tune`, `/autotune`, `/autotune-loop`).

### Working process
1. Install APK → onboarding wizard: enable **Accessibility service** (perception + taps), grant **Display over other apps** (capsule overlay), disable battery optimisation, configure the LLM (key / ChatGPT sign-in / custom endpoint), run a demo task.
2. You type or speak a task → the ReAct loop perceives (accessibility tree), plans, acts. A floating **Smart Capsule** follows across apps showing taps/swipes live — you can watch, **pause, take over, or send a note** at any point.
3. Optional Shizuku unlocks the **virtual display**: the agent works on a parallel background display while you keep using the phone.
4. Every session writes full traces (LLM calls, tool calls, perception snapshots) to on-device storage, pullable via ADB. No telemetry.

### Permission model (the strongest of the three)
- Banking, authenticator and crypto-wallet apps are **hard-blocked — no setting can override**.
- Unfamiliar apps prompt **per-app approval: always-allow / session-only / deny**.
- Accessibility is used only for the task typed; mic only during dictation; LLM requests go directly to the provider you configured.

### Fit for Vision
The closest design relative Vision has: subagent delegation ≈ the council; app-skills ≈ Vision's connector contract (one SKILL.md per app!); per-app approval tiers ≈ Vision's action classes; capsule ≈ the approval-gate UI; eval/autotune loop ≈ the testing sub-AI's job description. **Blocker for Sujith today: Android 12+ only — the Redmi 9A (Android 10) can't run it.**

---

## 2. Mika — https://github.com/wangzan101/Mika

**Shape:** a consumer-style agent *app* on the phone (Kotlin, Apache-2.0, ~8.3k stars, 42 releases, created 2026-10-29 — very new, fast-moving). The agent works on a **hidden background virtual display** while you use the phone normally.

### The brain
- **Perception/action:** vision-first — it looks at the screen and finds buttons "the way a person does"; no app APIs, no per-app integration. Works with any app or website.
- **App knowledge:** built-in plain-text knowledge files for ~30 apps and ~20 websites (incl. WhatsApp, Telegram, Gmail, GitHub, Instagram, YouTube, Uber) that tell it where things are in each app; the knowledge is written in Chinese, which the model reads fine. Anything not listed still works, just without the cheat-sheet.
- **Learning:** remembers preferences you state, and **turns finished tasks into skills** so repeats are faster/steadier.
- **Extras in the box:** built-in desktop-class browser (keeps your sign-ins), a per-conversation **Linux sandbox** (Python/Node/shell on files, arm64), schedules and conditions ("every Friday", "tell me only if it rains"), voice input, and a floating capsule to send your current screen ("how should I reply?").
- **Model layer:** presets for ~25 providers (DeepSeek, Qwen, Kimi, GLM, OpenRouter, Anthropic, Gemini, OpenAI, xAI, Groq, **Ollama / LM Studio for local models**, plus any custom OpenAI-compatible/Anthropic/Gemini endpoint) — or sign in with ChatGPT Plus/Pro, xAI or OpenRouter accounts. No Mika server; keys and memories encrypted on-device.

### Working process
1. Install APK → connect a model (key or account sign-in).
2. For app control: run the "Set up phone control" wizard — pair **wireless debugging** once from the phone itself. (Android turns wireless debugging off on Wi-Fi change/restart; with your permission Mika re-enables it itself.)
3. Give one sentence → it opens apps on the background screen, reads, taps, types, scrolls; a small live view lets you watch; **touch the page and it stops**; talk to it mid-task to correct; after a stop it reports where it got to and "continue" resumes.
4. **Ask mode (default):** it checks with you only before spending money (orders, payments) and does everything else on its own. **Autonomous mode** removes even that. Logins, verification codes and payments are **handed to you**; payment/password screens can't be screenshotted, which forces the handover.

### Requirements
Chat/web/files: Android 11+. **Operating apps: Android 12+, 14+ recommended.** Linux sandbox: arm64. Built-in compatibility self-check (12 checks).

### Fit for Vision
Two ideas worth taking: (1) **Ask vs Autonomous as modes** ≈ a simpler version of Vision's action classes; (2) **the computer bridge — AI tools on your PC can hand Mika tasks via CLI + Skill or MCP.** That is literally Vision's shape: PC brain → MCP → phone agent as the hands. **Blocker for Sujith today: same as ClosePaw — app control needs Android 12+, so not on the Redmi 9A.**

---

## 3. Open-AutoGLM — https://github.com/zai-org/Open-AutoGLM

**Shape:** a **framework + a phone-specialised model**, from Zhipu (zai-org). Python, Apache-2.0, ~26.6k stars, 106 commits. The agent code runs **on your computer**; the phone is driven over ADB (USB or Wi-Fi). Android 7.0+ (also HarmonyOS via HDC, iPhone via WebDriverAgent).

### The brain
- **The loop (their words):** screenshot → vision model understands the screen → outputs tap coordinates → ADB executes → repeat. `phone_agent/` package: `agent.py` (PhoneAgent), `adb/` (connection, screenshot, input, device), `actions/handler.py`, `config/` (app map + zh/en system prompts), `model/client.py` — an **OpenAI-compatible client**.
- **The model:** AutoGLM-Phone-9B (Chinese-app optimised) and AutoGLM-Phone-9B-Multilingual (English/international apps), open weights on Hugging Face/ModelScope. The framework ships no model — you either call a hosted API (Zhipu BigModel `autoglm-phone`, or ModelScope inference) or self-host the 9B with vLLM/SGLang (needs an NVIDIA GPU, ~24 GB VRAM recommended, ~20 GB download). The model thinks in an explicit chain (``) then emits one action per step (``).
- **Action vocabulary (complete):** `Launch, Tap, Type, Swipe, Back, Home, Long Press, Double Tap, Wait, Take_over`.
- **App coverage:** 50+ Android apps mapped by package name (mostly Chinese apps; the mechanism is generic — the screenshot loop works on any app).

### Working process
1. PC: Python 3.10+, install ADB, `pip install -r requirements.txt`.
2. Phone: developer mode + USB debugging (some phones also need "USB debugging (security settings)"), install + enable the **ADB Keyboard** app (that's the only on-phone install — it exists because ADB can't type into apps directly).
3. Start/connect the model service; run `python main.py --base-url … --model … "your task"` or via the Python API (`PhoneAgent(...).run(task)`). Wi-Fi ADB supported (`adb connect IP:5555`) so the phone needn't stay plugged in.
4. **Permission/safety hooks are Python callbacks you supply:** `confirmation_callback(message) -> bool` — the agent asks before a sensitive operation and proceeds only on a yes; `takeover_callback(message)` — for logins/captchas it stops and hands the phone to you, resuming when you say done. Screenshot failures (black screen = secure page, e.g. payment/password) are auto-detected and routed to takeover. Known limit (from an independent source-read comparison): the confirmation only fires when the model labels the action as sensitive — the gate is model-triggered, not rule-triggered, and the English system prompt teaches it less strongly than the Chinese one.

### Fit for Vision
The only one of the three that runs on Sujith's Redmi 9A, and the one shaped like Vision already: PC brain (Python, OpenAI-compatible model client), phone as hands. Its `confirmation_callback` / `takeover_callback` are exactly the shape of Vision's `gates.py` — Vision's Core can supply its own callbacks (WhatsApp/Telegram approval instead of a terminal y/n). Its fixed action vocabulary + `` model output is a clean contract to copy for a Vision "phone tool". Costs: hosted AutoGLM API (paid credits) or a GPU he doesn't have for self-hosting — the framework's client is OpenAI-compatible, but in practice it's tuned for the AutoGLM-Phone models.

---

## Side-by-side

| | ClosePaw | Mika | Open-AutoGLM |
|---|---|---|---|
| Brain lives | On the phone | On the phone | On your PC |
| Language | Kotlin | Kotlin | Python |
| Perception | Accessibility tree (+screenshots) | Screenshots/vision | Screenshots/vision |
| Phone link | Itself (accessibility) / virtual display via Shizuku | Wireless-debugging helper + virtual display | ADB (USB/Wi-Fi) |
| Min Android | 12 | 12 for app control (11 chat/web) | **7.0+** |
| Runs on Redmi 9A (Android 10) | ✗ | ✗ | **✓** |
| Permission design | Per-app approval tiers + hard-blocked app classes + pause/takeover capsule | Ask mode (asks before money) / Autonomous mode; logins+codes+payments handed to user | confirmation_callback + takeover_callback (model-triggered) |
| Memory/skills | Markdown memory (user/device/app) + per-app SKILL.md | Learns skills from finished tasks + app knowledge files | None built in (framework only) |
| Subagents | Yes (`delegate_task`) | Not stated | No |
| Model | Any OpenAI-compatible / ChatGPT sign-in | ~25 providers incl. local Ollama | AutoGLM-Phone-9B (hosted API or own GPU) |
| Maturity | Young (Sep 2026), 0 releases on the fork checked; Play Store closed-testing stage | Very new (Oct 2026) but 42 releases, ~8.3k stars | Biggest (26.6k stars) but commits slowed in 2026 |

## What Vision should take from each (build notes for December)
1. **From ClosePaw — the permission and knowledge patterns:** per-app approval tiers (always/session/deny), hard-blocked categories that no setting overrides, and a **per-app SKILL.md** that teaches the agent an app — a direct upgrade path for Vision's connector contract.
2. **From Mika — the interface patterns:** Ask vs Autonomous modes as user-facing simplicity on top of Vision's action classes; tasks-become-skills learning; and the **MCP bridge** — a PC brain handing tasks to a phone agent over MCP is Vision's cleanest route to phone hands later.
3. **From AutoGLM — the working phone layer for December:** the screenshot→VLM→action loop, the 10-action vocabulary, and the two callbacks. Vision's Core can drive AutoGLM's PhoneAgent as a *tool* while keeping approval in Vision's own gates — and it's the only stack that runs on the current phone.
4. **Shared lesson:** all three keep the model behind an OpenAI-compatible endpoint — the same bet Vision's router already made. The differentiator is never the model; it's the permission layer and the app knowledge.
