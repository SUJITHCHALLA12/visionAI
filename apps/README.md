# Vision apps (monorepo)

One brain, many faces. Every app is a thin client over the brain API
(`python -m vision --serve`, OpenAI-compatible, localhost by default):
`GET /health`, `GET /v1/models`, `POST /v1/chat/completions`.
No app holds model keys or bypasses approval gates; headless brain
denies gated writes by default.

| App | Path | Stack | Status |
|---|---|---|---|
| Brain | `vision/` | Python | Built: core, council, connectors, chain |
| Web | `apps/web/` | Static HTML/JS | Built: chat, status, digest, log |
| Android | `apps/android/` | Kotlin | Scaffold |
| iOS | `apps/ios/` | SwiftUI | Scaffold |
| Windows | `apps/windows/` | C# / WinUI-ready | Scaffold |
| Mac | `apps/mac/` | SwiftUI | Scaffold |

Shared contract: `docs/app-contract.md`.
