from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.api import analyses, app

client = TestClient(app)


def test_health() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_draft_without_llm_returns_200() -> None:
    response = client.post(
        "/api/draft",
        json={"message_id": "M1", "customer_id": "C1", "subject": "Hi", "body": "Where is my order?"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["blocked"] is True
    assert body["draft"] == ""
    assert body["language"] == "en"
    assert body["warnings"]


def test_analyze_upload(sample_csv: Path) -> None:
    with sample_csv.open("rb") as fh:
        response = client.post(
            "/api/analyze",
            params={"now": "2026-10-26T12:00:00Z"},
            files={"file": ("export.csv", fh, "text/csv")},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["total_unique_messages"] == 3
    assert body["messages"][0]["received_at"] == "2026-10-26T08:00:00Z"
    assert body["analysis_id"]


def test_message_page_filters_on_the_server(sample_csv: Path) -> None:
    analyses.clear()
    with sample_csv.open("rb") as fh:
        uploaded = client.post(
            "/api/analyze",
            params={"now": "2026-10-26T12:00:00Z"},
            files={"file": ("export.csv", fh, "text/csv")},
        )
    analysis_id = uploaded.json()["analysis_id"]
    first = client.get(f"/api/analyses/{analysis_id}/messages", params={"page_size": 2})
    assert first.status_code == 200
    page = first.json()
    assert page["total"] == 4
    assert page["matched"] == 4
    assert page["pages"] == 2
    assert [row["message_id"] for row in page["messages"]] == ["M001", "M002"]

    account = client.get(
        f"/api/analyses/{analysis_id}/messages",
        params={"q": "حساب", "counting": "unique", "page": 3, "page_size": 10},
    )
    assert account.status_code == 200
    body = account.json()
    assert [row["message_id"] for row in body["messages"]] == ["M004"]
    assert body["page"] == 1
    assert "email" in body["channels"]

    restored = client.get(f"/api/analyses/{analysis_id}")
    assert restored.status_code == 200
    assert restored.json()["total_unique_messages"] == 3
    assert len(restored.json()["messages"]) == 4

    by_column = client.get(
        f"/api/analyses/{analysis_id}/messages",
        params={"subject": "password", "message_id": "M004"},
    )
    assert [row["message_id"] for row in by_column.json()["messages"]] == ["M004"]

    missing = client.get("/api/analyses/missing/messages")
    assert missing.status_code == 404
    assert client.get("/api/analyses/missing").status_code == 404
    invalid = client.get(f"/api/analyses/{analysis_id}/messages", params={"category": "nope", "page": 0})
    assert invalid.status_code == 422
