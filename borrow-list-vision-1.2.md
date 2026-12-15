# Borrow list — VISION-1.2 (external repo) → Vision + Fury

*Draft appendix, written 2026-12-02. Not yet merged into `VISION-PLAN.md` — merge on Sujith's go.*
*Source repo: https://github.com/shaikhtaha258-maker/VISION-1.2 — public, MIT licence, 2 commits, two files: `vision.py` (assistant) + `interface.py` (hologram UI). macOS-only demo. Checked 2026-12-02 (README read; code not run).*

## What it is (honest summary)

A single-file macOS "Jarvis": wake phrase ("Hey Vision") or double-clap activation, a rule-based
command parser, Ollama for chat, a simple JSON memory file, and an OpenCV hologram UI with hand
gestures. No approval gates, no kill switch, no tests; speech recognition rides on Google's free
web API. Architecturally a demo — Sujith's Vision is already ahead of it on structure (council
routing, gates, hybrid router). What is worth mining is the **interaction layer only**.

## For Vision — voice phase (new; the current plan has no voice phase)

Suggested home: a new **Phase 7 — Voice**, after Phase 6, or fold items 1 + 4 into Phase 1
spine work. December-and-after; the skill ladder stays first.

1. **Layer-0 deterministic intent fast path (best pick).** Common commands matched by keyword
   rules with filler-word stripping *before* any model call — open app, search Google/YouTube,
   play a song, screenshot/photo, create folder, volume, battery, "remember that…", "what is my
   name". Sits in front of the council as a fast path: instant answers, saves API credits.
2. **Wake → active → sleep loop.** "Hey Vision" wakes it, it stays in continuous listening mode,
   "go to sleep" parks it until the wake phrase. Include its trick of listing several misheard
   wake-phrase variants.
3. **Double-clap activation.** ~30 lines of mic amplitude detection — a cheap second trigger
   alongside the wake word.
4. **Memory injected into the prompt.** Name + last 5 notes + recent conversation go into every
   LLM call's system prompt. Vision's memory is already richer; this is the cheap pattern that
   makes replies feel personal.
5. **edge-tts voice + speaking-state signal.** Free neural TTS; the UI turns red while it speaks
   (via a tiny state file). Maps onto Vision's website face as idle / listening / speaking states.
6. **Hologram look (inspiration only).** Animated OpenCV interface; hand-gesture rotate and
   two-hand pinch zoom are desktop-only and do not transfer — borrow the visual idea for the web
   face, not the code.

## For Fury — next build

- **A quick-command layer before the planner (one real pick).** Fury currently spends a Gemini
  call on every step; trivial commands ("open WhatsApp", "volume up", "go back") could be handled
  by local rules first — faster, cheaper, works offline. Fits beside the gates without touching
  them. Log as a Fury backlog item for the next build.

## What does NOT transfer

- All macOS-only bits: Finder folders, `osascript` volume, `screencapture`, `afplay`/`say`,
  `pmset` battery. Fury already has its own wake word and overlay status — nothing to take there.
- Google's free web speech recognition (needs internet, no gates) — Vision's voice input needs
  its own choice, not this one.
- Do not copy its architecture: no gates, no kill switch, no tests, single file. Borrow the
  interaction patterns listed above only.

## Merge instruction (when Sujith says go)

- Append items 1–6 to `VISION-PLAN.md` as a new Phase 7 (voice) in §15, and add the speaking
  states to §12 (website face).
- Add the Fury quick-command layer to the Fury backlog (`~/workspace/fury/PHASE-PLAN.md` or the
  furyAi repo issues — his call which).
- Attribution: MIT licence — a credit line to the source repo in the plan is enough.
