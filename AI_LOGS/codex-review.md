# Codex review session — 2026-12-18

This is a condensed record of observable requests, actions and results, not a verbatim transcript or private model reasoning. No credentials or customer message bodies are included.

**User request (translated):** Review the interview take-home against README completely, fix missing requirements, and make useful improvements that distinguish the submission. Earlier Cursor agents worked on it.

**Assistant actions and observations:**

- Read README, source, tests, existing writeup/log, export metadata and repository status. Existing `.env.example` was untracked and contained a live key. Moved its configuration to ignored `.env` and replaced the example with placeholders; advised key rotation.
- Installed Python dependencies in a local virtual environment and frontend dependencies. Existing Python tests passed, but this did not prove all requirements.
- Found Gregorian dates matching the Jalali parser; added regression checks. Input validation exposed delimiter-only records in both supplied CSVs. Excluded these records and regenerated predictions: 332 actual evaluation messages, 310 unique, 3 urgent.
- Found money-promise paraphrases escaping the draft blacklist. Added a finite reviewed sentence vocabulary: the model composes from it, and unreviewed output is blocked. Added mocked-provider tests without claiming model-quality evidence.
- Fixed stale drafts across uploads, disappearing empty editors, overlapping generation actions and incorrect copy-success reporting. Added browser-time analysis, visible invalid-date warnings, message search and duplicate provenance.
- Hardened model response handling, partial-batch fallback and cache failure behavior; moved blocking API analysis to a worker thread.
- Added CLI/predictions parity checker, regression tests and CI workflow. Reproduced 113/114 category accuracy and 1.0 severity precision/recall on existing labels. Corrected the writeup: tuned/reused labels are not an independent holdout; manual provenance was not verified in this review.
- Tried a real provider probe with local configuration. It failed with `LLMUnavailable`; saved that result instead of claiming successful model validation.
- Frontend install exposed missing platform dependencies, vulnerable tooling and an npm peer-resolution crash. Regenerated the lockfile with newer npm and updated Vite/Vitest; audit reported zero vulnerabilities. A later clean install initially collided with the running Vite process; stopped that process before retrying.
- Docker Desktop started, but its Linux engine returned HTTP 500 before building the project. Compose configuration validates. No Docker startup success or five-minute cold-start claim was made.
- Ran the API and Vite directly, then tested in real headless Edge: upload, RTL, canonical attention rows, exact live SLA transition without new requests, editable draft, actual clipboard copy and draft reset all passed. A separate real same-origin draft API check passed. The first browser assertion incorrectly expected only a number where README permits a label plus number; corrected the test to match the contract.

**Evidence:** `AUDIT.md`, tests, `scripts/verify_submission.py`, `reports/llm-validation.json`. Backend: 48 tests. Frontend: 12 tests. Browser: 2 tests. Limitations are documented, not treated as passing checks.

**Human follow-up:** Rotate the exposed provider key; restore working provider access and confirm label provenance; rerun Docker smoke checks once the local engine works. No changes were pushed and no messages were sent to the company.
