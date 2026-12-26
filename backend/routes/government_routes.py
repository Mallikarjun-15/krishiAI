"""Government Agricultural Schemes, Notification Center, and Admin Monitoring routes."""

from __future__ import annotations

from datetime import datetime, timezone
from flask import Blueprint, g, jsonify, request
from pydantic import ValidationError

from backend.database.mongo import get_db
from backend.database.schemas import MonitoringToggleRequest, SchemeQueryRequest
from backend.monitoring.notification_service import (
    get_unread_notifications,
    list_notifications,
    mark_all_notifications_read,
    mark_notification_read,
    seed_initial_schemes_and_notifications,
)
from backend.monitoring.scheduler import (
    get_monitoring_status,
    run_monitoring_cycle,
    set_monitoring_enabled,
)
from backend.utils.auth import admin_required, optional_token, token_required
from backend.utils.serializers import serialize_doc

gov_bp = Blueprint("government", __name__)


@gov_bp.get("/api/government/schemes")
def list_schemes():
    """List verified official government agricultural schemes from MongoDB."""
    db = get_db()
    seed_initial_schemes_and_notifications(db)
    category = request.args.get("category", "").strip()
    search = request.args.get("search", "").strip()

    query: dict = {}
    if category and category.lower() != "all":
        query["category"] = category
    if search:
        regex = {"$regex": search, "$options": "i"}
        query["$or"] = [{"scheme_name": regex}, {"summary": regex}, {"department": regex}]

    docs = list(db.government_schemes.find(query).sort("scheme_name", 1))
    return jsonify({"schemes": serialize_doc(docs)})


@gov_bp.post("/api/government/ask")
def ask_scheme_question():
    """Answer farmer questions on government schemes using ChromaDB RAG + Gemini."""
    try:
        payload = SchemeQueryRequest.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"error": "Invalid query", "details": exc.errors()}), 400

    from backend.agents.government_scheme_agent import run_government_scheme_agent

    res = run_government_scheme_agent(query=payload.query, language=payload.language)
    return jsonify(res)


@gov_bp.get("/api/government/notifications")
@optional_token
def get_notifications():
    """List official government updates with search, category, date filter, and sorting."""
    db = get_db()
    user_id = g.current_user["user_id"] if g.current_user else None
    search = request.args.get("search", "")
    category = request.args.get("category", "")
    date_from = request.args.get("date_from", "")
    sort_order = request.args.get("sort", "newest")
    limit = min(int(request.args.get("limit") or 50), 100)

    items = list_notifications(
        db=db,
        user_id=user_id,
        search=search,
        category=category,
        date_from=date_from,
        sort_order=sort_order,
        limit=limit,
    )
    return jsonify({"notifications": items, "count": len(items)})


@gov_bp.get("/api/government/notifications/unread")
@token_required
def get_unread():
    """Return unread notification count and items for authenticated user."""
    db = get_db()
    return jsonify(get_unread_notifications(db, g.current_user["user_id"]))


@gov_bp.patch("/api/notifications/<notification_id>/read")
@token_required
def mark_one_read(notification_id: str):
    """Mark a single notification as read for the authenticated user."""
    db = get_db()
    ok = mark_notification_read(db, g.current_user["user_id"], notification_id)
    if not ok:
        return jsonify({"error": "Notification not found."}), 404
    return jsonify({"message": "Notification marked as read.", "notification_id": notification_id})


@gov_bp.patch("/api/notifications/read-all")
@token_required
def mark_all_read():
    """Mark all notifications as read for the authenticated user."""
    db = get_db()
    count = mark_all_notifications_read(db, g.current_user["user_id"])
    return jsonify({"message": "All notifications marked as read.", "marked_count": count})


@gov_bp.get("/api/government/monitoring/status")
def monitoring_status():
    """Return public status of daily official source monitoring."""
    return jsonify(get_monitoring_status())


@gov_bp.post("/api/government/monitoring/run")
@admin_required
def trigger_monitoring_run():
    """Manually trigger an immediate check across permitted official portals (Admin only)."""
    db = get_db()
    result = run_monitoring_cycle(triggered_by=f"admin:{g.current_user['email']}", force=True)
    db.admin_activity.insert_one(
        {
            "admin_id": g.current_user["user_id"],
            "admin_email": g.current_user["email"],
            "action": "manual_monitoring_run",
            "new_updates_detected": len(result.get("new_updates", [])),
            "created_at": datetime.now(timezone.utc),
        }
    )
    return jsonify(result)


@gov_bp.get("/api/admin/monitoring/logs")
@admin_required
def admin_monitoring_logs():
    """Return monitoring run history and admin audit activity (Admin only)."""
    db = get_db()
    limit = min(int(request.args.get("limit") or 30), 100)
    logs = list(db.monitoring_logs.find().sort("started_at", -1).limit(limit))
    activity = list(db.admin_activity.find().sort("created_at", -1).limit(30))
    return jsonify(
        {
            "logs": serialize_doc(logs),
            "admin_activity": serialize_doc(activity),
            "status": get_monitoring_status(),
        }
    )


@gov_bp.post("/api/admin/monitoring/toggle")
@admin_required
def admin_toggle_monitoring():
    """Enable or disable scheduled daily government monitoring (Admin only)."""
    try:
        payload = MonitoringToggleRequest.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"error": "Invalid toggle payload", "details": exc.errors()}), 400

    enabled = set_monitoring_enabled(payload.enabled)
    db = get_db()
    db.admin_activity.insert_one(
        {
            "admin_id": g.current_user["user_id"],
            "admin_email": g.current_user["email"],
            "action": "toggle_monitoring",
            "enabled": enabled,
            "created_at": datetime.now(timezone.utc),
        }
    )
    return jsonify({"enabled": enabled, "status": get_monitoring_status()})


@gov_bp.get("/api/admin/overview")
@admin_required
def admin_overview():
    """Return platform-wide metrics for the Admin Dashboard (Admin only)."""
    db = get_db()
    return jsonify(
        {
            "counts": {
                "users": db.users.count_documents({}),
                "farmers": db.users.count_documents({"role": "farmer"}),
                "disease_predictions": db.disease_predictions.count_documents({}),
                "crop_recommendations": db.crop_recommendations.count_documents({}),
                "chat_turns": db.chat_history.count_documents({}),
                "government_schemes": db.government_schemes.count_documents({}),
                "government_notifications": db.government_notifications.count_documents({}),
                "monitoring_runs": db.monitoring_logs.count_documents({}),
            },
            "monitoring_status": get_monitoring_status(),
            "recent_admin_activity": serialize_doc(
                list(db.admin_activity.find().sort("created_at", -1).limit(10))
            ),
        }
    )
