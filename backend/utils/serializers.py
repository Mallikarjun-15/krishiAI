"""JSON serialization helpers for MongoDB documents."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from bson import ObjectId


def serialize_doc(doc: Any) -> Any:
    """Recursively convert ObjectId and datetime fields to JSON-safe strings."""
    if doc is None:
        return None
    if isinstance(doc, list):
        return [serialize_doc(item) for item in doc]
    if isinstance(doc, dict):
        out: dict[str, Any] = {}
        for key, value in doc.items():
            if key == "_id":
                out["id"] = str(value)
            elif isinstance(value, ObjectId):
                out[key] = str(value)
            elif isinstance(value, datetime):
                out[key] = value.isoformat()
            elif isinstance(value, (dict, list)):
                out[key] = serialize_doc(value)
            else:
                out[key] = value
        return out
    if isinstance(doc, ObjectId):
        return str(doc)
    if isinstance(doc, datetime):
        return doc.isoformat()
    return doc
