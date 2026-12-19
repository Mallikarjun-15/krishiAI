"""Real-time Weather Intelligence routes using Open-Meteo API."""

from __future__ import annotations

from datetime import datetime, timezone
from flask import Blueprint, g, jsonify, request

from backend.agents.weather_agent import run_weather_agent
from backend.config import Config
from backend.database.mongo import get_db
from backend.utils.auth import optional_token, token_required
from backend.utils.serializers import serialize_doc

weather_bp = Blueprint("weather", __name__, url_prefix="/api/weather")


@weather_bp.get("/current")
@optional_token
def get_current_weather():
    """Fetch real-time weather and farming guidance by location name or GPS coordinates."""
    location = request.args.get("location")
    lat_raw = request.args.get("lat")
    lon_raw = request.args.get("lon")
    language = request.args.get("language", "en").strip().lower()
    if language not in Config.ALLOWED_LANGUAGES:
        language = "en"

    lat = None
    lon = None
    if lat_raw is not None and lon_raw is not None:
        try:
            lat = float(lat_raw)
            lon = float(lon_raw)
        except ValueError:
            return jsonify({"error": "Invalid latitude or longitude values."}), 400

    result = run_weather_agent(location=location, latitude=lat, longitude=lon, language=language)
    if not result.get("weather_available"):
        return jsonify(result), 502 if "unavailable" in result.get("error", "").lower() else 400

    db = get_db()
    user_id = g.current_user["user_id"] if g.current_user else None
    db.weather_history.insert_one(
        {
            "user_id": user_id,
            "location": result["location"],
            "latitude": result["latitude"],
            "longitude": result["longitude"],
            "current": result["current"],
            "advisories": result["advisories"],
            "retrieved_at": datetime.now(timezone.utc),
        }
    )
    return jsonify(result)


@weather_bp.get("/history")
@token_required
def get_weather_history():
    """Return authenticated farmer's recent weather queries."""
    db = get_db()
    docs = list(
        db.weather_history.find({"user_id": g.current_user["user_id"]})
        .sort("retrieved_at", -1)
        .limit(30)
    )
    return jsonify({"history": serialize_doc(docs)})
