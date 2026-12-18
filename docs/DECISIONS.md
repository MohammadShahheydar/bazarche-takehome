# Decisions worth defending

| Decision | Why | Cost / limitation | Evidence |
| --- | --- | --- | --- |
| Deterministic business-time engine; semantic classification is separate | A model should not invent holiday arithmetic. UI can update without quota usage. | Calendar needs explicit updates after 1405. | Shared fixtures, frozen browser clock test. |
| Rule fallback with per-message provenance | An unavailable provider should not stop triage or silently look like successful AI analysis. | Rules miss ambiguous language; source is not confidence. | Partial-provider regression test and transparency panel. |
| AI composes only reviewed reply sentences | A blacklist cannot exclude all paraphrases of financial commitments. | Less personalization; arbitrary safe prose may also be blocked. | Adversarial guard regressions; human editing remains available. |
| One canonical message, reply closes group | Resends should not inflate volume or leave already-handled work in the queue. | Assumes normalized body identifies a resend for that customer. | Dedup/group-answer tests. |
| Explicit report snapshot from browser time | A decision export should explain the screen at export time, not retain upload-time urgency. | Identifiers are still customer-related data; export is not anonymous. | Snapshot boundary test; message bodies and drafts excluded. |
| Synthetic demo uses the real pipeline | A reviewer can exercise the app immediately and distinguish demonstration data from actual exports. | When a provider is configured, clicking demo can consume classification quota. | Real-browser test; visible synthetic-data label. |
| Small React/FastAPI app, no autonomous sending or agent framework | The task needs triage and human approval. More orchestration would add quota and failure modes without solving a requirement. | This is not a production support platform. | Original scope and API contracts. |

## Research applied to this repository

[OpenAI: Harness engineering](https://openai.com/index/harness-engineering/) describes making repository knowledge navigable, exposing observable behavior, and using feedback loops to guide agent work. Here that becomes a short AGENTS.md, explicit contracts, actual classification provenance and executable verification. It is not evidence that these exact choices guarantee hiring.

[Anthropic: Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents) emphasizes incremental progress, durable session context and testing against real application behavior. Here that becomes factual AI logs, a requirement/evidence audit, and browser tests rather than completion claims based only on code inspection.

These are engineering practices adapted to the task, not a ranking of individual “vibe coders.” Existing development-label scores remain explicitly distinguished from independent model evaluation.
