# Submission review — 2026-12-18

The implementation has been reviewed against the original README. It is substantially implemented, but **a 100% completion claim is not justified**: Docker startup remains unverified because Docker Hub denied the base-image download (HTTP 403), and the live LLM provider probe failed. Neither is counted as a passing check.

| Requirement | Evidence / result |
| --- | --- |
| Tehran Saturday–Wednesday, 09:00–17:00, supplied 1405 holidays | Python SLA tests, shared calendar fixtures and TypeScript SLA tests pass. No external holiday calendar replaces the brief. |
| Exactly two business hours is urgent; answered messages are handled | Boundary tests and real-browser clock test pass. |
| Resends count once; preserve all actual message rows | Canonical earliest-message grouping and group replies tested. Empty separator records excluded. |
| Persian digits and order references | Order extraction tests pass. |
| Persian page direction and readable English messages | `html dir=rtl`; message element directions; actual Edge browser test passes. |
| One sorted attention list including not-yet-overdue severe messages | Browser test verifies two eligible rows, ordering, exclusion of resend and answered message. |
| Browser time and refresh without model/network calls | Clock advances across SLA; count and row agree; analysis request count remains one and draft requests zero. |
| Same-origin `/api/draft` | Actual HTTP call through Vite's `/api` proxy returns 200 with the documented fields. Nginx route reviewed; container route not executed because Docker failed. |
| On-click drafts, editable approval that only copies | Browser test with mocked generation checks empty editor remains editable, blank approval is disabled, clipboard contains Sara's edited text, and re-upload clears old drafts. |
| Unavailable/unsafe model output | API and mocked provider tests block with empty draft; conservative exact-sentence guard rejects unreviewed output. Live provider generation remains unverified. |
| Original CLI JSON schema | `scripts/verify_submission.py` executes the CLI and checks exact top-level and per-message fields. |
| `predictions.csv` | 332 nonempty message records; 310 unique messages; 3 urgent originals. Exact row order/schema and parity with CLI at `2026-04-15T07:00:00Z` pass. |
| Classification quality | Existing 114 development labels: 113 correct categories; severity precision/recall 1.0. These are keyword-rule results on reused labels, not independent LLM evidence. |
| One-command Docker startup | Compose configuration validates. Restarting Docker Desktop fixed the engine HTTP 500; client/server both report API 1.45. Build now reaches Docker Hub but fetching `python:3.12-slim` returns HTTP 403. Startup and five-minute target remain unverified. |
| Deliverables | Predictions, concise writeup, AI session notes, run instructions, CI, repeatable contract checker and browser tests are present. No public deployment or remote push performed. |

## Verification commands

- Backend: `cd backend` then `python -m pytest -q` — **49 passed**.
- Frontend: `cd frontend` then `npm test` — **14 passed**; `npm run build` succeeds.
- Actual browser: `npx playwright test` with `PLAYWRIGHT_CHANNEL=msedge` and `E2E_BASE_URL=http://127.0.0.1:5173` — **3 passed**, using the real local API and Vite proxy. The successful draft is explicitly mocked; clipboard and editing are real. The demo test checks report download and mobile overflow, saves screenshots, and reports zero axe violations for the tested desktop state under WCAG 2 A/AA and 2.1 AA tags. This is not a full accessibility certification.
- Submission parity: `python scripts/verify_submission.py` — passed.
- Frontend dependency audit after upgrades: zero reported vulnerabilities. This is not a comprehensive security certification.
- Live provider probe: `reports/llm-validation.json` records `LLMUnavailable`; no live accuracy claim is made.

## Fixes made in this review

1. Removed phantom blank CSV messages and the empty prediction ID; regenerated predictions.
2. Distinguished Gregorian dates from Jalali dates; rejected invalid later-month Jalali day 31. Added visible warnings for invalid dates and validation for ambiguous message/customer identifiers.
3. Passed browser time to analysis, refreshed it after upload, and aligned API calendar SLA with configured SLA.
4. Reset drafts on upload; kept empty drafts editable; disabled overlapping draft actions and empty approval; reported clipboard failure accurately.
5. Replaced blacklist-only draft acceptance with a finite reviewed sentence vocabulary. Model composition remains optional and quota-limited; free-form output is blocked rather than silently replaced.
6. Validated malformed model responses, preserved earlier batch results when a later batch fails, made cache persistence best-effort, and moved synchronous analysis off the API event loop. Added a 20 MiB upload cap.
7. Moved the real example credential into ignored `.env`; replaced `.env.example` with safe defaults. **Rotate the previously exposed key before using it again.**
8. Updated frontend tooling and lockfile, added CI, browser tests, artifact parity checks, searchable message history and visible duplicate provenance.
9. Added a responsive RTL workspace, synthetic live demo, actual per-message model/rule provenance and partial-fallback counts, attention eligibility details, and privacy-conscious JSON decision snapshots. The original CLI schema and evaluation predictions still pass parity checks.
10. Added a short AGENTS.md, documented decisions and a five-minute demo guide. CI now defines browser tests against Docker with healthchecks and retained evidence; that remote job has not been run in this session.

## Remaining limits before claiming full readiness

- Restore Docker Hub access (base-image pull currently returns HTTP 403) and run a clean `docker compose up --build`; exercise `/api/draft` through Nginx and the documented Docker CLI. A valid Compose file alone does not establish startup success.
- Configure a working provider, rotate the key, then rerun the opt-in model probe. Freeze independent labels before making further classification changes. Both the existing manual-label provenance and earlier claimed holdout methodology need human confirmation.
- Keyword rules are intentionally approximate, particularly negation, unusual Finglish and competing intents. The supplied development scores are not a guarantee on unseen messages.
- Draft composition is intentionally restrictive. It trades personalization for an enforceable no-promises boundary; Sara's manual edits are her responsibility.
- Official holidays beyond 1405 are not supplied. Add an explicit next-year calendar before applying the SLA there.
- CI files are provided, but no remote CI run is claimed. Original AI session notes are preserved as historical notes, not independently verified transcripts.
