"""Soil & Crop Recommendation routes (Random Forest Classifier)."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from bson import ObjectId
from flask import Blueprint, Response, g, jsonify, request, send_from_directory
from pydantic import ValidationError

from backend.config import Config
from backend.database.mongo import get_db
from backend.database.schemas import SoilRecommendationRequest
from backend.utils.auth import optional_token, token_required
from backend.utils.serializers import serialize_doc

crop_bp = Blueprint("crop", __name__, url_prefix="/api/crop")


@crop_bp.get("/info")
def crop_model_info():
    """Return Random Forest metrics and supported crop labels."""
    from backend.agents.soil_crop_agent import get_crop_model_info

    return jsonify(get_crop_model_info())


@crop_bp.get("/artifacts/<path:filename>")
def crop_artifact(filename: str):
    """Serve Random Forest evaluation artifacts."""
    allowed = {"confusion_matrix.png", "feature_importance.png", "crop_metrics.json"}
    safe_name = Path(filename).name
    if safe_name not in allowed:
        return jsonify({"error": "Artifact not found."}), 404
    target = Config.CROP_MODEL_DIR / safe_name
    if not target.exists():
        return jsonify({"error": f"Artifact '{safe_name}' has not been generated yet."}), 404
    return send_from_directory(Config.CROP_MODEL_DIR, safe_name)


@crop_bp.post("/recommend")
@optional_token
def recommend_crop():
    """Predict suitable crops from validated NPK, pH, temperature, humidity, and rainfall."""
    try:
        payload = SoilRecommendationRequest.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"error": "Invalid soil or climate parameters.", "details": exc.errors()}), 400

    try:
        from backend.agents.soil_crop_agent import run_soil_crop_agent

        result = run_soil_crop_agent(payload.model_dump(), language=payload.language)
    except FileNotFoundError as exc:
        return jsonify({"error": str(exc)}), 503

    db = get_db()
    now = datetime.now(timezone.utc)
    user_id = g.current_user["user_id"] if g.current_user else None

    doc = {
        "user_id": user_id,
        "language": payload.language,
        **result,
        "created_at": now,
    }
    ins = db.crop_recommendations.insert_one(doc)
    result["recommendation_id"] = str(ins.inserted_id)
    result["created_at"] = now.isoformat()
    return jsonify(result)


@crop_bp.get("/history")
@token_required
def crop_history():
    """Return authenticated farmer's crop recommendation history."""
    db = get_db()
    docs = list(
        db.crop_recommendations.find({"user_id": g.current_user["user_id"]})
        .sort("created_at", -1)
        .limit(50)
    )
    return jsonify({"history": serialize_doc(docs)})


@crop_bp.get("/report/<recommendation_id>")
def download_crop_report(recommendation_id: str):
    """Download a PDF report for a stored soil & crop recommendation."""
    db = get_db()
    try:
        oid = ObjectId(recommendation_id)
    except Exception:
        return jsonify({"error": "Invalid recommendation ID."}), 400

    doc = db.crop_recommendations.find_one({"_id": oid})
    if not doc:
        return jsonify({"error": "Recommendation record not found."}), 404

    from backend.utils.pdf_report import generate_crop_report_pdf

    pdf_bytes = generate_crop_report_pdf(doc)
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="KrishiAI_Crop_Report_{recommendation_id}.pdf"'
        },
    )
