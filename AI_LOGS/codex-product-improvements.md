# Product and evidence pass — 2026-12-18

Condensed observable session record, not a verbatim transcript.

User asked for research-backed improvements that would make the interview submission demonstrate strong AI-assisted development judgment. Assistant explained that hiring cannot be guaranteed and searched primary engineering sources from OpenAI and Anthropic. Sources and applications are recorded in docs/DECISIONS.md; no ranking of individual vibe coders was claimed.

Implemented:
- Responsive Persian workspace with visual priority, clear import/empty/loading states and attention-first layout.
- Explicitly synthetic six-message demo generated at browser time and submitted through the real pipeline.
- Actual category provenance from the classifier, inherited by resends; counts exclude duplicates. Partial provider fallback is visible. No invented confidence scores or model reasoning.
- Attention eligibility details, current-time JSON decision export excluding message bodies/drafts, and regression tests preserving the exact CLI contract.
- Automated accessibility check, mobile overflow check, report-download test and screenshots from real headless Edge. Screenshots were opened and visually reviewed.
- Short agent context map, decision/tradeoff document, truthful five-minute presentation guide, Docker healthchecks and a CI browser job with artifacts.

Verified locally: 49 Python tests, 14 frontend tests, production build, CLI/prediction parity, and 3 real-browser tests. Axe reported zero violations in the scanned demo state, not a whole-product accessibility guarantee. Existing model-access and Docker-engine limits remain documented; no independent quality score, remote CI run or hiring guarantee was invented.

No live provider requests were made in this pass. Browser success drafts were mocked; classification and the unavailable-provider API route were real. The local demo uses offline rules because the directly launched backend does not automatically load .env. With configured provider variables, clicking the demo can consume classification quota.
