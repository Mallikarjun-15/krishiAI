"""Change detection and deduplication for official government announcements."""

from __future__ import annotations

import hashlib
from typing import Any
from pymongo.database import Database


def compute_notice_hash(title: str, source_url: str) -> str:
    """Create a deterministic SHA-256 hash to prevent duplicate notifications."""
    normalized_title = " ".join((title or "").lower().split())
    normalized_url = (source_url or "").strip().lower()
    raw = f"{normalized_url}::{normalized_title}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def filter_new_notices(db: Database, notices: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return only notices whose content_hash is not already stored in MongoDB."""
    new_items: list[dict[str, Any]] = []
    seen_batch: set[str] = set()

    for notice in notices:
        content_hash = compute_notice_hash(notice.get("title", ""), notice.get("source_url", ""))
        if content_hash in seen_batch:
            continue
        seen_batch.add(content_hash)

        exists = db.government_notifications.find_one({"content_hash": content_hash}, {"_id": 1})
        if not exists:
            item = dict(notice)
            item["content_hash"] = content_hash
            new_items.append(item)

    return new_items
