"""MongoDB Atlas connection manager and collection index setup."""

from __future__ import annotations

import logging
from typing import Any, Optional

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from backend.config import Config

logger = logging.getLogger(__name__)

COLLECTIONS = (
    "users",
    "farmer_profiles",
    "chat_history",
    "disease_predictions",
    "treatment_recommendations",
    "crop_recommendations",
    "weather_history",
    "government_schemes",
    "government_notifications",
    "user_notifications",
    "monitoring_logs",
    "admin_activity",
)


class DatabaseError(RuntimeError):
    """Raised when MongoDB is not configured or unreachable."""


_client: Optional[Any] = None
_db: Optional[Database] = None


def init_db(uri: Optional[str] = None, db_name: Optional[str] = None, use_mock: Optional[bool] = None) -> Database:
    """Initialize MongoDB client and ensure required collection indexes."""
    global _client, _db

    resolved_mock = Config.USE_MONGOMOCK if use_mock is None else use_mock
    resolved_uri = (uri if uri is not None else Config.MONGODB_URI).strip()
    resolved_name = (db_name if db_name is not None else Config.MONGODB_DB_NAME).strip() or "krishiai"

    if resolved_mock:
        import mongomock

        _client = mongomock.MongoClient()
        _db = _client[resolved_name]
        _ensure_indexes(_db)
        logger.info("Initialized in-memory mongomock database '%s' for testing.", resolved_name)
        return _db

    if not resolved_uri:
        raise DatabaseError(
            "MONGODB_URI is not configured. Set MONGODB_URI in your .env file to connect to MongoDB Atlas."
        )

    try:
        _client = MongoClient(resolved_uri, serverSelectionTimeoutMS=5000)
        _client.admin.command("ping")
        _db = _client[resolved_name]
        _ensure_indexes(_db)
        logger.info("Connected to MongoDB database '%s'.", resolved_name)
        return _db
    except PyMongoError as exc:
        _client = None
        _db = None
        raise DatabaseError(f"Failed to connect to MongoDB: {exc}") from exc


def get_db() -> Database:
    """Return active database instance, initializing it lazily if needed."""
    global _db
    if _db is not None:
        return _db
    return init_db()


def reset_db_cache() -> None:
    """Reset cached client/database handles (primarily for tests)."""
    global _client, _db
    if _client is not None:
        try:
            _client.close()
        except Exception:
            pass
    _client = None
    _db = None


def check_db_health() -> dict[str, Any]:
    """Return database connectivity status without throwing."""
    if Config.USE_MONGOMOCK:
        try:
            db = get_db()
            return {"status": "connected", "mode": "mongomock", "database": db.name}
        except Exception as exc:
            return {"status": "error", "mode": "mongomock", "detail": str(exc)}

    if not Config.MONGODB_URI:
        return {
            "status": "not_configured",
            "mode": "mongodb_atlas",
            "detail": "MONGODB_URI environment variable is not set.",
        }

    try:
        db = get_db()
        db.client.admin.command("ping")
        return {"status": "connected", "mode": "mongodb_atlas", "database": db.name}
    except Exception as exc:
        return {"status": "error", "mode": "mongodb_atlas", "detail": str(exc)}


def _ensure_indexes(db: Database) -> None:
    """Create indexes for all 12 KrishiAI collections."""
    db.users.create_index([("email", ASCENDING)], unique=True)
    db.users.create_index([("role", ASCENDING)])

    db.farmer_profiles.create_index([("user_id", ASCENDING)], unique=True)

    db.chat_history.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.chat_history.create_index([("session_id", ASCENDING), ("created_at", ASCENDING)])

    db.disease_predictions.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.treatment_recommendations.create_index([("crop", ASCENDING), ("disease", ASCENDING)])
    db.crop_recommendations.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.weather_history.create_index([("user_id", ASCENDING), ("retrieved_at", DESCENDING)])

    db.government_schemes.create_index([("scheme_id", ASCENDING)], unique=True)
    db.government_schemes.create_index([("category", ASCENDING)])

    db.government_notifications.create_index([("content_hash", ASCENDING)], unique=True)
    db.government_notifications.create_index([("detected_at", DESCENDING)])
    db.government_notifications.create_index([("category", ASCENDING)])

    db.user_notifications.create_index(
        [("user_id", ASCENDING), ("notification_id", ASCENDING)],
        unique=True,
    )
    db.user_notifications.create_index([("user_id", ASCENDING), ("is_read", ASCENDING)])

    db.monitoring_logs.create_index([("started_at", DESCENDING)])
    db.admin_activity.create_index([("admin_id", ASCENDING), ("created_at", DESCENDING)])
