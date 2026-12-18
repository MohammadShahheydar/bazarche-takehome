# Repository map for AI-assisted work

Read the original task in README.md before changing behavior. Current evidence and limitations are in AUDIT.md; decisions are in docs/DECISIONS.md. Do not equate development-label accuracy with held-out model quality.

- `backend/app/analysis.py`: shared API/CLI pipeline. The CLI's exact schema is a contract; additional provenance belongs only in detailed API reports.
- `backend/app/sla.py`, `frontend/src/sla.ts`: business time. Shared calendar fixtures must stay aligned. Browser clock owns live UI urgency; ticks must never call the API or model.
- `backend/app/classify.py`, `llm.py`: rule fallback and batched/cached model classifications. Record actual provenance, not inferred confidence.
- `backend/app/drafts.py`: untrusted customer text, on-click generation, finite reviewed output vocabulary. Never relax the guard merely to make a test pass.
- `frontend/e2e/`: real upload/clock/clipboard, demo, responsive layout and accessibility checks. Successful generation is mocked; same-origin API is exercised separately.

Checks: `python -m pytest -q` from backend, `python scripts/verify_submission.py` from root; `npm test` and `npm run build` from frontend. With the app running, `npx playwright test` from frontend. On Windows this workspace uses `.venv/Scripts/python.exe` and installed Edge via `PLAYWRIGHT_CHANNEL=msedge`.

Never log or commit `.env`, provider credentials, customer texts or private agent reasoning. The optional `scripts/probe_llm.py` consumes real quota; ordinary tests do not. Keep AI_LOGS as concise factual session records, and keep WRITEUP.md within one page. Make changes small enough to verify; avoid adding infrastructure without a concrete user need.
