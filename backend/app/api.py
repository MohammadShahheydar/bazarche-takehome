"""HTTP API used by the dashboard frontend."""
from __future__ import annotations

import io
from typing import Any, Literal

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from .analysis import analyze, parse_now
from .drafts import detect_language, generate
from .message_page import page_messages
from .store import analyses

CategoryName = Literal["delivery", "payment", "refund", "product_quality", "account", "other"]

app = FastAPI(title="Bazarcheh Support Triage", version="0.4.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/analyze")
async def analyze_upload(
    file: UploadFile = File(...),
    now: str | None = Query(default=None, description="ISO-8601 UTC timestamp"),
) -> dict[str, Any]:
    content = await file.read(20 * 1024 * 1024 + 1)
    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="CSV exceeds 20 MiB")
    if not content:
        raise HTTPException(status_code=400, detail="uploaded file is empty")
    try:
        reference_time = parse_now(now)
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=400, detail=f"invalid 'now': {exc}") from exc
    try:
        report = await run_in_threadpool(analyze, io.BytesIO(content), now=reference_time, include_details=True)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    report["analysis_id"] = analyses.put(report["messages"], report)
    return report


@app.get("/api/analyses/{analysis_id}")
def get_analysis(analysis_id: str) -> dict[str, Any]:
    """Reload one upload after a browser refresh. The id is unguessable and not durable."""
    report = analyses.get_report(analysis_id)
    if report is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    response = dict(report)
    response["analysis_id"] = analysis_id
    return response


@app.get("/api/analyses/{analysis_id}/messages")
def list_analysis_messages(
    analysis_id: str,
    q: str = Query(default="", max_length=200),
    message_id: str = Query(default="", max_length=200),
    order_ref: str = Query(default="", max_length=200),
    subject: str = Query(default="", max_length=200),
    body: str = Query(default="", max_length=200),
    category: CategoryName | None = None,
    classification_source: Literal["llm", "rules"] | None = None,
    counting: Literal["unique", "duplicate"] | None = None,
    channel: str | None = Query(default=None, max_length=80),
    received_from: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    received_to: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict[str, Any]:
    """One page of the messages table. Column filters apply before pagination."""
    messages = analyses.get(analysis_id)
    if messages is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    page_result = page_messages(
        messages,
        q=q,
        message_id=message_id,
        order_ref=order_ref,
        subject=subject,
        body=body,
        category=category,
        classification_source=classification_source,
        counting=counting,
        channel=channel,
        received_from=received_from,
        received_to=received_to,
        page=page,
        page_size=page_size,
    )
    page_result["analysis_id"] = analysis_id
    return page_result


class DraftRequest(BaseModel):
    message_id: str
    customer_id: str | None = None
    subject: str = ""
    body: str = ""


@app.post("/api/draft")
def draft_reply(req: DraftRequest) -> dict[str, Any]:
    """Always 200. An unavailable model is a blocked draft, not an error or a hang."""
    try:
        return generate(req.message_id, req.subject, req.body)
    except Exception:
        return {
            "message_id": req.message_id,
            "draft": "",
            "language": detect_language(req.subject, req.body),
            "blocked": True,
            "warnings": ["مدل زبانی در دسترس نیست."],
        }
