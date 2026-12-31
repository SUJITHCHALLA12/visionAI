# Free-tier provider setup (no paid API)

Vision's router already speaks OpenAI-compatible Chat Completions, so a
free-tier provider plugs into the "local" slot — no code change, no
paid key. Put the key in `.env` or the secrets vault, never in code.
Free limits change often: check the provider's current free tier
before relying on it, and keep `VISION_MONTHLY_CAP_INR` set.

## Option A — Groq (free tier, OpenAI-compatible)

```env
VISION_LOCAL_BASE_URL=https://api.groq.com/openai/v1
VISION_LOCAL_API_KEY=<your-groq-key>
VISION_LOCAL_MODEL=llama-3.3-70b-versatile
```

## Option B — Google Gemini (free tier, OpenAI-compatible endpoint)

```env
VISION_LOCAL_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
VISION_LOCAL_API_KEY=<your-gemini-key>
VISION_LOCAL_MODEL=gemini-2.0-flash
```

## Option C — fully local Ollama (no key, no network)

```env
VISION_LOCAL_BASE_URL=http://localhost:11434/v1
VISION_LOCAL_API_KEY=ollama
VISION_LOCAL_MODEL=llama3.1:8b
```

Quick tasks route to this slot first; deep tasks prefer cloud only if
`OPENAI_API_KEY` is set. With no cloud key, everything runs free.
Layer-0 tasks (time/date/remember/recall) need no provider at all.
