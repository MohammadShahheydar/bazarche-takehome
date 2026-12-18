"""In-memory analyses for the messages table.

The upload response still carries the rows the attention queue and the
decision export need. This store only serves later filtered pages. It is
process-local, keeps the newest analyses, and must not be logged: the rows
include customer text.
"""
from __future__ import annotations

from collections import OrderedDict
from threading import Lock
from typing import Any
from uuid import uuid4


class AnalysisStore:
    def __init__(self, limit: int = 8) -> None:
        self._limit = limit
        self._items: OrderedDict[str, dict[str, Any]] = OrderedDict()
        self._lock = Lock()

    def put(self, messages: list[dict[str, Any]], report: dict[str, Any] | None = None) -> str:
        analysis_id = uuid4().hex
        snapshot = [dict(message) for message in messages]
        body = {key: value for key, value in (report or {}).items() if key not in {"messages", "analysis_id"}}
        body["messages"] = snapshot
        with self._lock:
            self._items[analysis_id] = body
            while len(self._items) > self._limit:
                self._items.popitem(last=False)
        return analysis_id

    def get(self, analysis_id: str) -> list[dict[str, Any]] | None:
        found = self._lookup(analysis_id)
        if found is None:
            return None
        return found["messages"]

    def get_report(self, analysis_id: str) -> dict[str, Any] | None:
        return self._lookup(analysis_id)

    def _lookup(self, analysis_id: str) -> dict[str, Any] | None:
        with self._lock:
            found = self._items.get(analysis_id)
            if found is None:
                return None
            self._items.move_to_end(analysis_id)
            return found

    def clear(self) -> None:
        with self._lock:
            self._items.clear()


analyses = AnalysisStore()
