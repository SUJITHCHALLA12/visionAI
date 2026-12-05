# Future AI Components

The user has described a larger VISION with five additional AIs to be developed later. The supplied handoff and project prompt do not define their names, jobs, autonomy, or how they should coordinate. This note deliberately records that as an open design area rather than guessing.

## Stable constraint for now

Build one reliable central orchestrator and one shared reasoning path first. Later AI components should be added behind explicit contracts and invoked by the central orchestrator when their defined responsibilities require them. Platform adapters should continue to reach the same brain.

## Reserved slots

- Future AI 1 — role TBD
- Future AI 2 — role TBD
- Future AI 3 — role TBD
- Future AI 4 — role TBD
- Future AI 5 — role TBD

Before implementation, define for each component: purpose, input/output contract, allowed tools/data, whether it can take actions, approval requirements, failure behavior, and how the central orchestrator uses its result. Avoid creating five agents that all independently answer the same user request.

Related: [[00 - VISION Central Brain]], [[02 - Central Orchestrator]], [[08 - Decisions and Build Sequence]].
