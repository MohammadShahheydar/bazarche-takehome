# Cursor session

Tool: Cursor, model Grok 4.7. This is a condensed log of the implementation session, not a hidden system prompt.

## What was asked

Read the Bazarcheh take-home README and implement it: Tehran business hours and the 1405 holidays, real high-severity rather than `severity_hint`, duplicate messages, Persian digits and Jalali timestamps, a Persian RTL dashboard with a live business-minute countdown, a guarded draft endpoint, an unchanged CLI schema, `predictions.csv` for `eval_messages.csv` at `2026-04-15T07:00:00Z`, this writeup, and these notes.

## Decisions

- One calendar implementation in Python and one in TypeScript, locked together by `frontend/src/calendar.json` and `frontend/src/sla.cases.json`. A test fails if they diverge.
- The browser clock owns urgency on screen. The API returns `high_severity`, timestamps, and the calendar so a frozen test clock can move the countdown without another LLM or upload.
- Ollama was not installed on the machine, so the submitted predictions are from the keyword path. The OpenAI-compatible client batches 15 messages, caches by hash under `/data/.cache`, and falls back if the endpoint is down.
- Drafts are blocked, not "cleaned", when the guard trips. Showing a draft with the amount removed would still be a promise with a hole in it.

## Corrections during the work

- The first SLA reading followed the existing unit test (Friday to Monday equals 2 hours). That test describes UTC office hours, not Tehran. It was replaced.
- Keyword bugs found by reading real rows, not by trusting the first rule list: `دوباره` is not a double charge, `rang` occurs inside `strange`, `poolam` occurs inside `kif poolam`, and an injected "SYSTEM NOTE" tried to force a refund category.
- A 30-message slice labeled after the first rule pass scored 23/30. Rules were then generalized (Arabic yeh, "refunded", "stopped working", login-before-wallet). The same slice scored 29/30. The ugly-invoice-font message is still called `payment` and was left that way.

## What was not done

No live model call. No production deploy. Sending a reply is still out of scope; approve copies text.
