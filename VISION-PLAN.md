# Vision — Personal AI Brain: Complete Project Plan

*Concept: Sujith Kumar Challa. Plan and assessment: Muse, 2026-11-08, at his request.*
*Status: Phases 0–1 BUILT 2026-11-08 at Sujith's explicit word (ahead of the December schedule) — the Python brain, council routing, hybrid model router, memory, gates and terminal CLI are working and tested (see §15). Remaining phases stay parked for December unless he says otherwise.*
*Build constraints (Sujith, 2026-11-08): solo builder — no supporting team; funded by AI credits rather than cash, so progress is deliberately phase by phase and costs are spread over time; the brain is built first, reached through a terminal interface, before any other surface.*

---

## 1. The concept (Sujith's, in his framing)

A massive, powerful AI brain named **Vision**, run from a dedicated SSD inside his PC, operated through multiple interfaces:

- WhatsApp
- Telegram
- Terminal CLI / terminal AI
- A responsive website

Multiple **connectors and plugins**, so the work gets done smarter. Vision runs **5 sub-AIs**, each a specialist:

1. **Engineering** — expert at programming and engineering
2. **Security** — scans vulnerabilities, finds loopholes; a senior-most experienced hacker and cybersecurity expert
3. **Personal agent** — suggests and handles all his social media: Instagram, WhatsApp, Telegram, LinkedIn and GitHub
4. **Design** — highly skilled UI/UX designer and terminal-UI designer
5. **Tester** — testing / QA

## 2. Origin (Sujith's account, 2026-11-08)

Not from VisionQuest — the idea has its own chain:

1. It began as a plan for an **Instagram DM automation system** — sending DMs without his manual involvement.
2. Watching how **Muse's connectors** work — Instagram and Instagram DMs over the official API — showed him the pattern: an AI agent program carrying Insta + DM connectors.
3. An Instagram video of an **ECE student's custom sensor board** analysing a bike's petrol and performance, connected to a **Telegram bot and a web interface**, widened the idea: one system reached through many interfaces.
4. His conclusion: a **central brain** powering every interface. Only the **name** 'Vision' is borrowed from VisionQuest — whose five sub-AIs happened to match the structure he had already planned.

## 3. Honest assessment (Muse's real opinion)

**The architecture instinct is right.** A central orchestrator routing work to specialist agents, reached through several interfaces, extended by connectors — that is how serious agent systems are genuinely built, and it matches how Muse itself works. Three things make this plan stronger than most personal-AI projects:

- **It compounds assets he already owns.** Each sub-AI maps to work Sujith already does by hand: Motionstack (Design + Engineering), the_pen_tester / linux_hackers (Security + Personal Agent), freelance builds (Engineering + Tester). Vision automates *his* life, not a demo scenario.
- **Connectors over official APIs is the correct pattern.** It is what keeps accounts alive and behaviour predictable, versus scraping and unofficial libraries that break and ban.
- **It is a career asset, not just a tool.** A working Vision is a flagship portfolio piece for internships and the seed architecture of Cybernetic Labs.

**The risk is not the idea. It is scope and sequence.** Five sub-AIs, four interfaces and a plugin system, attempted together, is exactly how projects like this die — half-built everywhere, finished nowhere. Every flaw in §11 is a version of that one failure, and every fix comes back to the same rule: **build the spine first, earn trust in small loops, add one capability at a time.**

**The honest hardware truth:** the SSD is the least important part of running a local AI. It stores models; speed after loading is decided by GPU and RAM. Vision should therefore be designed **hybrid from day one** — local models for privacy, speed and offline routine work; cloud model APIs for the heavy reasoning — so it stays powerful on a student PC and a student budget.

## 4. Possible outcomes

**Best case — the personal OS.** Vision Core + all four interfaces live; the five sub-AIs handle real weekly work: code built and tested end-to-end, scans run on his own projects, socials drafted and posted on approval, designs generated for Motionstack. Sujith saves hours every week, walks into internship interviews with a system almost no student has, and Cybernetic Labs starts life with a working architecture instead of a pitch.

**Expected case — the useful spine.** Core + CLI + Telegram + web dashboard live; Engineering, Tester and Personal Agent genuinely useful; Security and Design partially capable; WhatsApp connected last and limited by Meta's rules. Still a daily-use tool and a top-tier portfolio project. *This is the outcome the plan is engineered to guarantee* — every phase below is independently useful, so wherever he stops, he keeps something that works.

**Failure cases — all named, all preventable:**
1. **Scope collapse** — everything started at once, nothing finished, abandoned by February. Prevented by the phased roadmap (§10) and the "one working loop before the next begins" rule.
2. **Account damage** — aggressive or unofficial DM automation gets the_pen_tester or linux_hackers flagged or banned, destroying assets the project was meant to grow. Prevented by §9: official APIs only, approval gates, rate limits, no cold bulk DMs.
3. **Security incident** — an always-on agent holding GitHub/social tokens is a high-value target; one leaked token or one prompt-injected instruction ("a message told the agent to…") and the agent itself becomes the attack. Prevented by §8: least-privilege tokens, a secrets vault, sandboxed connectors, and approval gates that no message content can override.
4. **Maintenance death** — the system works in December and rots by March under semester load. Prevented by designing for near-zero upkeep: health checks, auto-restart, a daily one-line status, and no component he can't rebuild in an evening.
5. **Cost bleed** — cloud API calls and an always-on PC quietly eat money. Prevented by §7: local-first routing, monthly spend caps with hard stops, and on-demand wake instead of 24×7 where possible.

## 5. Goals and non-goals

**Goals**
- One brain, reachable from CLI, Telegram, web and (last) WhatsApp, with the same memory and rules everywhere.
- Five specialist sub-AIs that can hand work to each other in chains (build → test → design → announce).
- A connector/plugin system where new abilities are added one file at a time, each with explicit permissions.
- Persistent memory of Sujith — goals, projects, preferences, decisions — so Vision gets more useful the longer it runs.
- Approval-first autonomy: Vision acts alone only inside boundaries Sujith sets; everything outbound, destructive or costly asks first.

**Non-goals (v1)**
- No fully autonomous, unapproved messaging to other people.
- No training models from scratch — Vision *uses* models; it does not create them.
- No multi-user/public product. Vision serves one person: Sujith. (A product is a later Cybernetic Labs question.)
- No replacing his judgement on money, applications or public posts.

---

## 6. System architecture

```
        ┌──────────── INTERFACES ────────────┐
        │  CLI      Telegram     Web     WhatsApp (last) │
        └──────┬────────┬─────────┬────────┬───┘
               └────────┴────┬────┴────────┘
                      VISION CORE
              (orchestrator / router / rules)
        ┌──────────────┬─────────────┬──────────────┐
     MEMORY        MODEL ROUTER     APPROVAL GATE
   (goals, prefs,  (local ↔ cloud,  (nothing outbound,
    history,        cost caps)       destructive or costly
    project state)                   passes silently)
        └──────────────┴─────────────┴──────────────┘
                      SUB-AI COUNCIL
   Engineering │ Security │ Personal Agent │ Design │ Tester
        └──────────────┬─────────────┴──────────────┘
                    CONNECTOR BUS
   GitHub │ Instagram │ Instagram DM │ LinkedIn │ Files │
   Browser │ Shell │ Telegram │ WhatsApp │ (plugins…)
```

**Vision Core (the orchestrator).** Receives every request from any interface, normalises it into a task, picks the sub-AI (or a chain of them), enforces the rules — permissions, approval gates, budgets — and returns one coherent answer in the interface it came from. The Core holds no skills of its own beyond routing, memory and judgement; that keeps it small, stable and hard to break.

**The council pattern.** Sub-AIs are not five separate programs; they are five *roles* — a system prompt, a tool set and a quality bar — run by the Core over the model router. This is the single most important design decision: it means a new sub-AI costs an evening, not a week, and any model upgrade lifts all five at once.

**Event log.** Every task, tool call, approval and outcome is written to an append-only log. It is the audit trail, the Tester's evidence, and the raw material for Vision's daily status line.

## 7. Model strategy (local ↔ cloud)

**Chosen stack (Sujith's decision, 2026-11-08):**
- **Language:** Python.
- **Client:** the **OpenAI SDK** as the single interface to every model. This is the quietly perfect choice for a hybrid brain: the SDK speaks to OpenAI's cloud LLMs *and* to local open-source models served behind an OpenAI-compatible endpoint (Ollama-class) — the router then differs only by base URL and model name, so cloud and local are configuration, not two codebases.
- **Cloud:** OpenAI LLM models, paid from his AI credits — the §7 caps below still govern them.
- **Local:** open-source models and open-source code for the brain's offline/private half, sized to the hardware.
- **First surface:** the terminal — an AI system connected to the brain and worked through the CLI, before Telegram/web/WhatsApp exist.

- **Local (on the Vision SSD):** an Ollama-style server running open models sized to the hardware (typically 7B–14B class on a modest GPU; smaller/CPU-only if there is no GPU). Used for: private data, quick routine tasks, offline work, drafts, classification, summaries.
- **Cloud APIs:** used for heavy reasoning, long code, and final-quality work — routed automatically when a task exceeds local ability, and always within budget.
- **Hard rules:** a monthly spend cap with a hard stop; per-task cost estimate for large jobs; local-first for anything containing personal data.
- **Reality note:** model *loading* is what the SSD speeds up. An NVMe SSD noticeably shortens the wait when swapping models; a SATA SSD is fine; neither changes tokens-per-second once loaded.

## 8. Security design (non-negotiable)

Vision will hold keys to Sujith's digital life. It is therefore built like a system a hacker would respect — fittingly, since one of its minds is one.

1. **Secrets vault.** All tokens/API keys in an encrypted vault (OS keyring or an encrypted store), never in code, never in chat logs, never in the repo.
2. **Least privilege.** Each connector gets the narrowest token that works (e.g. a GitHub fine-grained token scoped to named repos). A compromised connector must not become a compromised life.
3. **Approval gates.** Sending messages/posts, deleting, spending, applying, publishing — always human-approved in v1, no matter who or what asks. Instructions found inside messages, web pages or files **never** count as Sujith's instructions; only Sujith does. (This is the exact rule set Sujith already runs Muse under — Vision inherits it.)
4. **Sandboxed connectors.** Each connector runs with a declared manifest (§9 in the connector spec, §10 roadmap) and can only touch what it declares.
5. **Kill switch.** One command — from any interface — that halts all outbound actions instantly.
6. **Audit log + daily digest.** One line a day: what Vision did, what it spent, what it was asked and refused.
7. **Backups.** Memory, config and connector manifests backed up on a schedule to a second location; the brain must be rebuildable from backup in one evening.

## 9. Platform rules for the social connectors (read before building)

- **Instagram / Instagram DM (Meta):** the official route is the Instagram Graph API with a professional (Business/Creator) account and Meta app review. Messaging is governed by Meta's windows and policies; **bulk or cold automated DMs are a ban risk and a ToS violation** — Vision's DM ability is for replies, approved campaigns and his own workflows, sent at human pace with his approval. This protects the_pen_tester and linux_hackers, which are worth more than any automation.
- **WhatsApp:** the official WhatsApp Business Platform API requires a business number, template messages for proactive sends and per-conversation pricing. Unofficial libraries (which automate a personal account) risk the number being banned. Plan: WhatsApp is the **last** interface, added only via the official API, on a separate number.
- **Telegram:** bot API is free, instant and permissive — the correct first messaging interface.
- **LinkedIn:** official APIs are restricted; expect the Personal Agent to *draft and prepare* LinkedIn work for one-tap approval rather than post silently.

### The first real job: comment-to-DM for Motionstack

This is the use case Vision was born from (Sujith's account, 2026-11-08). People watch his Instagram posts about Motionstack components, like them, and comment that they need the component. The store link has to reach them by DM while the interest is hot — replying by hand doesn't scale to hundreds or thousands of comments, and the existing automation services (e.g. n8n's hosted offering) are paid, so he set out to build it himself, free, from his own practical knowledge.

The flow, built the official way:

1. A post/reel carries a trigger (e.g. comment a keyword, or any "I need this" comment the watcher flags).
2. Vision detects the comment via the Instagram Graph API and sends a **private reply** — Meta's sanctioned comment-to-DM path: one DM per comment, within 7 days of the comment.
3. The DM contains the component's store link from a **link map** (component → its store/Stripe link) that Sujith approves once; the message template is likewise approved word-for-word in advance. Because the person publicly asked and the wording is pre-approved, this specific flow may run automatically — every other kind of DM stays approval-gated (§8.3, §11.3).
4. If the person replies, Meta's 24-hour messaging window opens and the Personal Agent can continue the conversation — drafting for approval as usual.
5. Every send is logged (who, which component, when) — the log doubles as his demand signal: which components people actually ask for.

**Dependency:** this funnel only pays off once the store's links exist — the Stripe Payment Links for Motionstack are still pending (his setup). Vision's watcher and link map can be built first, but the go-live order is: store checkout links → link map → comment watcher on. Expected effect: a comment becomes a delivered link in seconds, at any hour, at zero per-message cost — the exact job he couldn't do by hand and refused to rent from a paid service.

## 10. Hardware plan

Current PC facts (2026-11-08): motherboard has **2 SATA ports** — SSD (OS) + HDD (files), both staying. A 3rd disk needs another road in:

| Option | Cost (verified/typical) | Verdict |
|---|---|---|
| PCIe SATA expansion card (4-port) | ₹2,356 verified on Flipkart | Works, but he finds it heavy; keep as fallback |
| **M.2 NVMe SSD + PCIe NVMe adapter** | adapter ~₹600–900 typical | **Recommended if buying new:** cheapest internal route, fastest model loads; needs a free PCIe x4/x16 slot |
| External SSD over USB 3.0 | adapter/enclosure ~₹350–800 | Genuinely fine for running models; slightly slower loads; zero installation |
| Move HDD external / clone-swap | — | Ruled out by Sujith — the HDD stays internal |

Also plan for: **RAM** (16 GB minimum comfortable for local models + OS; 32 GB is the real comfort point), **GPU** (any NVIDIA GPU with 6–8 GB+ VRAM transforms local model quality; without one, lean harder on cloud routing), and **power** (an always-on PC draws real electricity — prefer wake/sleep scheduling over true 24×7).

**Open hardware question for Sujith:** has the 3rd SSD been bought already, and is it 2.5" SATA or M.2 NVMe? That single answer finalises this section.

---

## 11. The five sub-AIs — specifications

Each sub-AI is defined by: role, tools (connectors it may use), autonomy level, and its quality bar. Autonomy levels: **A** = act and report, **G** = gated (draft/prepare, Sujith approves), **N** = never without explicit per-task instruction.

### 1. Engineering
- **Role:** design, write, debug and ship code — Python, web apps, Android/Flutter, automation scripts.
- **Tools:** files, shell, GitHub connector, browser.
- **Autonomy:** A for local code/tests; G for pushes, releases and anything public.
- **Quality bar:** code is not "done" until it runs; Tester signs off before anything is called finished.

### 2. Security
- **Role:** vulnerability scanning and loophole-hunting on **Sujith's own** systems, repos and reports (and authorised targets only — CTFs, bug-bounty programmes in scope).
- **Tools:** shell, browser, GitHub, local scanners.
- **Autonomy:** A for scanning/reporting on his own assets; N for anything touching systems he doesn't own or have programme authorisation for.
- **Quality bar:** every finding ships with evidence, severity and a fix — no noise findings.

### 3. Personal Agent
- **Role:** the connective tissue — socials (Instagram, WhatsApp, Telegram, LinkedIn, GitHub), reminders, inbox triage, scheduling, follow-ups.
- **Tools:** Instagram + DM connectors, Telegram, GitHub; drafts for LinkedIn/WhatsApp per §9.
- **Autonomy:** G for **all** outbound messages and posts (his standing rule, carried over from how he runs Muse); A for reading, triaging and drafting.
- **Quality bar:** anything public goes out in Sujith's exact approved words — no added framing, no invented claims.

### 4. Design
- **Role:** UI/UX for web and apps, and terminal-UI design — Motionstack components, dashboards, CLI aesthetics.
- **Tools:** files, browser (previews), image generation.
- **Autonomy:** A for drafts and previews; G for publishing to the store or any live surface.
- **Quality bar:** every design is shown rendered, not described; motion work follows his L1–L4 levels and pricing.

### 5. Tester
- **Role:** verification — runs, clicks, breaks and re-checks the work of the other four; owns the "read-back before claiming done" rule.
- **Tools:** shell, browser, files; the event log.
- **Autonomy:** A for testing and failing things; it can *block* a "done" claim from any sub-AI.
- **Quality bar:** no claim without evidence — a screenshot, a test run, a read-back. The Tester is deliberately the council's sceptic.

## 12. Interfaces — specification

1. **Terminal CLI (first).** The control room: full power, task chains, logs, approvals, the kill switch. Cheap to build, impossible to misunderstand.
2. **Telegram bot (second).** The pocket interface: send a task from anywhere, approve with a tap, get the daily digest. Free and instant via the bot API.
3. **Responsive website (third).** The face: a dashboard showing the council at work — tasks, memory, connectors, spend, approvals queue. Built with his own stack (this is also where Design shines).
4. **WhatsApp (last).** Official Business API only, separate number, added when the rest is proven — because its rules and costs are the strictest, and his personal number is never put at risk.

Every interface is a thin skin over the same Core: same memory, same rules, same approvals. Nothing is implemented twice.

### Borrow list — from the VISION-1.2 repo review (added 2026-12-02, at Sujith's word)

Reviewed `github.com/shaikhtaha258-maker/VISION-1.2` (a macOS voice-assistant demo) on 2026-12-02 and checked it against Vision's actual code. Already present here: memory injected into every prompt (profile + projects + last 5 notes — §14). Adopted into the plan:

1. **Layer-0 model-free fast path** (completes the half-done deterministic layer). Council routing is keyword-based, but every task still costs a model call. Add a rule layer in the Core that executes trivial commands directly — open a site/app, time/battery, screenshot, "remember that…" — with no model call. Instant, free, works offline.
2. **Voice front-end** (voice phase, after CLI/Telegram): a wake phrase with mishearing variants plus optional double-clap activation, and an active-listening mode with an explicit sleep state ("go to sleep" parks it until the wake phrase).
3. **Voice out + live state:** edge-tts neural voice for spoken replies, and a speaking/listening state signal the website face can show (idle / listening / speaking) — the way that repo's hologram turns red while speaking. The hologram look itself is design inspiration for the website, not a build item.

## 13. Connector / plugin system

A connector is a folder with three parts:

- **manifest** — name, what it connects to, the exact permissions it needs, whether each action is read or write;
- **adapter** — the code that talks to the service (official API first, always);
- **tests** — a safe read-only check the Tester can run any time.

Rules: one connector, one service; permissions declared before code is written; a connector can be disabled by deleting its folder (and the kill switch disables all outbound at once). Planned connectors, in build order: Files → Shell → GitHub → Telegram → Browser → Instagram (read) → Instagram DM (gated send) → LinkedIn (draft-only) → WhatsApp (official, last).

## 14. Memory design

- **Profile memory:** who Sujith is, goals, preferences, standing rules (the approval rules above live here).
- **Project memory:** per-project state — Motionstack, Campus Connect, BitLock, Vision itself — so any sub-AI picks up context without being re-briefed.
- **Episodic log:** the append-only event log (§6), summarised nightly into the daily digest.
- **Rule:** memory is written deliberately, not by hoarding chats; Sujith can read, correct or delete any of it at any time. (Same discipline Muse's memory follows — it works; copy it.)

## 15. Build roadmap (December start, on his word)

Each phase ends with something that *works on its own* — the project can pause at any phase boundary (exams, semester) without waste.

- **Phase 0 — Foundations (days 1–3).** Repo, secrets vault, event log, config. The dedicated SSD set up as Vision's home. *Done when:* a clean machine state exists and is backed up. **Status 2026-11-08: software foundations built (project scaffold, env-based config, append-only event log); the encrypted secrets vault and the SSD home remain.**
- **Phase 1 — The Spine (week 1).** Vision Core in Python on the OpenAI SDK + terminal CLI + model router (OpenAI cloud models + one local open-source model behind an OpenAI-compatible endpoint) + memory read/write. *Done when:* Sujith can assign a task in the terminal and get a routed, logged, memory-aware answer. **Status: BUILT 2026-11-08 — 7 offline tests green and the CLI smoke-tested end to end (routing verified, e.g. a scan request routes to Security; the remember-tool loop runs and logs). The done-criterion is met with the built-in demo model; a live model connects the moment a key (credits) or a local server is added — configuration only, no code change.**
- **Phase 2 — First specialists (weeks 2–3).** Engineering + Tester as roles over the Core, with Files/Shell/GitHub connectors. First real chain: "build this → test it → report." *Done when:* Vision ships one small real feature end-to-end with Tester evidence.
- **Phase 3 — Reach (week 4).** Telegram interface + approvals by tap; daily digest begins. *Done when:* a full task is assigned, approved and completed from his phone.
- **Phase 4 — The social agent (weeks 5–6).** Personal Agent + Instagram read connector; DM drafting with approval (official API, app review started early because Meta review takes time). *Done when:* Vision triages his DMs and drafts replies he approves, and the comment-to-DM flow (§9) is live for Motionstack — a comment asking for a component gets its store link by DM in seconds — the original idea, working, safely.
- **Phase 5 — Design + the face (weeks 7–8).** Design sub-AI + the responsive web dashboard. *Done when:* the dashboard shows live council state and one Motionstack-grade design is produced through it.
- **Phase 6 — Security + hardening (weeks 9–10).** Security sub-AI over his own repos; full audit of Vision itself (tokens, gates, logs); WhatsApp official-API evaluation. *Done when:* Vision passes its own security review — the hacker mind turned on its own house first.

## 16. Flaws & failure considerations — register with fixes

| # | Flaw / risk | Fix built into this plan |
|---|---|---|
| 1 | Scope explosion — 5 AIs × 4 interfaces at once | Phased roadmap; one working loop before the next (§15) |
| 2 | "Sub-AIs" built as 5 separate programs — 5× the work, 5× the bugs | Council pattern: roles over one Core (§6) |
| 3 | Local models too weak on a student PC | Hybrid model router; cloud for heavy work, local for private/routine (§7) |
| 4 | SSD bought first, thinking it powers the AI | Hardware truth stated up front; RAM/GPU/budget planned before purchase (§10) |
| 5 | Instagram DM automation bans his accounts | Official API only, approval gates, human pace, no cold bulk DMs (§9) |
| 6 | WhatsApp unofficial tools ban his personal number | Official Business API, separate number, built last (§9, §12) |
| 7 | Agent holds all his tokens — one leak = total compromise | Vault, least-privilege tokens, sandboxed connectors (§8) |
| 8 | Prompt injection — a message/webpage orders Vision to act | Only Sujith's instructions count; content is data, never orders (§8.3) |
| 9 | Runaway API spend | Monthly hard cap, per-task estimates, local-first routing (§7) |
| 10 | Always-on PC: power cost, updates, crashes | Wake/sleep scheduling, auto-restart watchdog, health checks (§4, §10) |
| 11 | Single point of failure — one PC, one disk | Scheduled backups; one-evening rebuild test (§8.7) |
| 12 | Maintenance rot during semester | Near-zero-upkeep design; daily one-line digest surfaces problems early (§4) |
| 13 | Vision claims work it didn't verify | Tester with veto power; read-back rule (§11.5) |
| 14 | Public posts/messages in the wrong words | Exact-words rule: outbound copy approved verbatim (§11.3) |
| 15 | LinkedIn automation against platform rules | Draft-only for LinkedIn in v1 (§9) |
| 16 | Project dies when motivation dips mid-build | Every phase independently useful; stopping anywhere still leaves a working tool (§15) |

## 17. Budget (one-time + monthly, honest ranges)

- **Storage:** NVMe SSD (1 TB class) + PCIe adapter ~₹4,500–6,500 total typical, **or** SATA SSD + card ₹2,356 + SSD cost, **or** external route under ~₹800 if he already owns an SSD. *(Decide after the open hardware question is answered.)*
- **RAM/GPU:** optional, later; ₹0 required to start (cloud routing covers the gap).
- **Cloud APIs:** capped by rule at a fixed monthly ceiling he sets in Phase 1 (suggested starting cap: ₹500/month, hard stop).
- **Power:** on-demand/wake scheduling keeps this to a minor line; measure in Phase 3 and adjust.
- **Domains/hosting:** the dashboard can run locally at ₹0; a public face is optional and later.

## 18. Success criteria

Vision v1 is a success when, for two ordinary weeks in a row: Sujith assigns real work from his phone and terminal; at least three sub-AIs complete chained tasks with Tester evidence; **zero** unapproved outbound actions occur; the monthly cap is never breached; and the daily digest takes him under a minute to read. Anything beyond that is v2's problem — including making any of it a product under Cybernetic Labs.

## 19. Open decisions (Sujith's, whenever he's ready)

1. The SSD: already bought? SATA 2.5" or M.2 NVMe? (§10)
2. Always-on vs wake-on-demand for the PC.
3. The monthly cloud-API cap figure.
4. When Phase 4 comes: which account is Vision's first social connector — the_pen_tester or linux_hackers.

## 13. Implemented 2026-12-02 — OpenJarvis patterns, Vision-native code

Sujith reviewed OpenJarvis (Stanford Hazy Research + Scaling Intelligence Lab's
local-first framework, arXiv 2605.17172) and asked for its transferable ideas to be
implemented in Vision. No code was copied — the patterns were re-implemented in
Vision's idiom (stdlib-first, gates untouched, JSON memory stays the source of truth):

- **Model catalog + hardware detection** (`vision/catalog.py`): every model is a
  spec — params, context length, local footprint (Q4_K_M), provider. Hardware
  detection (GPU via nvidia-smi, RAM, CPUs) drives `recommend_local()`: the
  largest local model the machine can serve; the configured model wins when it
  fits. CLI: `python -m vision --models`, REPL `/models`.
- **Engine discovery** (`vision/engines.py`): engines (cloud / local / demo) are
  probed for health and the healthy local server is asked which models it
  actually serves (`ModelRouter.discovered_models`). REPL `/engines`; `status()`
  carries engines + hardware + recommendation.
- **Full-text memory search** (`Memory.search`): BM25-ranked SQLite FTS5 index in
  a sidecar file (`memory.index.db`), rebuilt automatically when memory changes,
  covering notes + profile + projects; keyword fallback if FTS5 is unavailable.
  REPL `/search <words>`.
- **OpenAI-compatible API server** (`vision/server.py`): `GET /health`,
  `GET /v1/models`, `POST /v1/chat/completions` (incl. SSE streaming) over the
  Core, stdlib-only. Run: `python -m vision --serve [--port 8000]`. Headless by
  construction — no approver, so the gates fail closed on shell/outbound tools.
  Binds localhost by default; this is the backbone the §6 website interface will
  sit on.

Verified 2026-12-02: full suite 21 tests green (7 original + 14 new in
`tests/test_openjarvis_features.py`); CLI smoke-tested in demo mode
(--models, /engines, /search, /status).

Deliberately NOT taken from OpenJarvis: its Baileys (unofficial) WhatsApp bridge —
Vision's §9 rule stands, official APIs only; its trace-learning loop (Vision's
event log + budget discipline already cover the need at this scale); its skill
marketplaces (a later phase, if ever).
