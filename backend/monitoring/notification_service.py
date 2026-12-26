"""Notification persistence, multilingual summary storage, and read-tracking service."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from bson import ObjectId
from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database

from backend.rag.document_loader import get_seed_scheme_documents
from backend.services.gemini_service import summarize_government_update_multilingual
from backend.utils.serializers import serialize_doc


def seed_initial_schemes_and_notifications(db: Database) -> None:
    """Ensure verified baseline schemes exist in MongoDB government_schemes collection."""
    now = datetime.now(timezone.utc)
    for doc in get_seed_scheme_documents():
        db.government_schemes.update_one(
            {"scheme_id": doc.scheme_id},
            {
                "$setOnInsert": {
                    "scheme_id": doc.scheme_id,
                    "scheme_name": doc.scheme_name,
                    "department": doc.department,
                    "category": doc.category,
                    "source_url": doc.source_url,
                    "effective_date": doc.effective_date,
                    "summary": doc.summary,
                    "eligibility": doc.eligibility,
                    "benefits": doc.benefits,
                    "application_procedure": doc.application_procedure,
                    "required_documents": doc.required_documents,
                    "deadline_info": doc.deadline_info,
                    "created_at": now,
                }
            },
            upsert=True,
        )


def save_verified_notifications(db: Database, new_notices: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Summarize and store newly detected verified government notices in MongoDB & ChromaDB."""
    saved: list[dict[str, Any]] = []
    now = datetime.now(timezone.utc)

    for item in new_notices:
        summaries = summarize_government_update_multilingual(
            title=item["title"],
            scheme_name=item.get("scheme_name", "Government Agriculture Scheme"),
            raw_text=item.get("raw_text", item["title"]),
            source_url=item["source_url"],
        )

        record = {
            "title": item["title"],
            "scheme_name": item.get("scheme_name", "Agricultural Update"),
            "department": item.get("department", "Official Government Portal"),
            "published_date": item.get("published_date", now.strftime("%Y-%m-%d")),
            "detected_at": now,
            "category": item.get("category", "General Update"),
            "summary": summaries.get("en", item["title"]),
            "summaries": summaries,
            "eligibility": item.get("eligibility", "Refer to official portal notice for full eligibility terms."),
            "deadline": item.get("deadline", "See official source URL"),
            "source_url": item["source_url"],
            "portal_url": item.get("portal_url", item["source_url"]),
            "content_hash": item["content_hash"],
            "verified": True,
        }

        res = db.government_notifications.insert_one(record)
        record["_id"] = res.inserted_id
        saved.append(serialize_doc(record))

        try:
            from backend.rag.vector_store import index_dynamic_update

            index_dynamic_update(
                update_id=str(res.inserted_id),
                title=record["title"],
                scheme_name=record["scheme_name"],
                department=record["department"],
                category=record["category"],
                source_url=record["source_url"],
                published_date=record["published_date"],
                summary_text=record["summary"],
            )
        except Exception:
            pass

    return saved


def list_notifications(
    db: Database,
    user_id: Optional[str] = None,
    search: str = "",
    category: str = "",
    date_from: str = "",
    sort_order: str = "newest",
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Query government notifications with search, category, date filter, sorting, and read state."""
    query: dict[str, Any] = {}
    if category and category.lower() != "all":
        query["category"] = category
    if date_from:
        query["published_date"] = {"$gte": date_from}
    if search.strip():
        regex = {"$regex": search.strip(), "$options": "i"}
        query["$or"] = [
            {"title": regex},
            {"scheme_name": regex},
            {"department": regex},
            {"summary": regex},
        ]

    direction = ASCENDING if sort_order == "oldest" else DESCENDING
    docs = list(
        db.government_notifications.find(query).sort("detected_at", direction).limit(limit)
    )

    read_ids: set[str] = set()
    if user_id:
        user_reads = db.user_notifications.find({"user_id": user_id, "is_read": True})
        read_ids = {str(r["notification_id"]) for r in user_reads}

    serialized = []
    for d in docs:
        item = serialize_doc(d)
        item["is_read"] = item["id"] in read_ids
        serialized.append(item)
    return serialized


def get_unread_notifications(db: Database, user_id: str) -> dict[str, Any]:
    """Return unread count and unread notifications for a user."""
    all_notifs = list_notifications(db, user_id=user_id, limit=100)
    unread = [n for n in all_notifs if not n.get("is_read")]
    return {"unread_count": len(unread), "notifications": unread}


def mark_notification_read(db: Database, user_id: str, notification_id: str) -> bool:
    """Mark one notification as read for the given user."""
    try:
        oid = ObjectId(notification_id)
    except Exception:
        return False

    exists = db.government_notifications.find_one({"_id": oid}, {"_id": 1})
    if not exists:
        return False

    db.user_notifications.update_one(
        {"user_id": user_id, "notification_id": notification_id},
        {
            "$set": {
                "user_id": user_id,
                "notification_id": notification_id,
                "is_read": True,
                "read_at": datetime.now(timezone.utc),
            }
        },
        upsert=True,
    )
    return True


def mark_all_notifications_read(db: Database, user_id: str) -> int:
    """Mark all currently stored notifications as read for the given user."""
    now = datetime.now(timezone.utc)
    ids = [str(d["_id"]) for d in db.government_notifications.find({}, {"_id": 1})]
    for nid in ids:
        db.user_notifications.update_one(
            {"user_id": user_id, "notification_id": nid},
            {
                "$set": {
                    "user_id": user_id,
                    "notification_id": nid,
                    "is_read": True,
                    "read_at": now,
                }
            },
            upsert=True,
        )
    return len(ids)
