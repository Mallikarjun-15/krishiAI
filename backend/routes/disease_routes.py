"""Crop Disease Detection & Verified Treatment Recommendation routes."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from bson import ObjectId
from flask import Blueprint, Response, g, jsonify, request, send_from_directory

from backend.config import Config
from backend.database.mongo import get_db
from backend.utils.auth import optional_token, token_required
from backend.utils.serializers import serialize_doc

disease_bp = Blueprint("disease", __name__, url_prefix="/api/disease")


@disease_bp.get("/info")
def disease_model_info():
    """Return EfficientNetB0 evaluation metrics and exact supported crops/diseases."""
    from backend.agents.crop_disease_agent import get_disease_model_info

    return jsonify(get_disease_model_info())


@disease_bp.get("/artifacts/<path:filename>")
def disease_artifact(filename: str):
    """Serve evaluation plots (confusion_matrix.png, training_history.png)."""
    allowed = {"confusion_matrix.png", "training_history.png", "disease_metrics.json"}
    safe_name = Path(filename).name
    if safe_name not in allowed:
        return jsonify({"error": "Artifact not found."}), 404
    target = Config.DISEASE_MODEL_DIR / safe_name
    if not target.exists():
        return jsonify({"error": f"Artifact '{safe_name}' has not been generated yet."}), 404
    return send_from_directory(Config.DISEASE_MODEL_DIR, safe_name)


@disease_bp.post("/predict")
@optional_token
def predict_disease():
    """Analyze an uploaded plant leaf image and return disease prediction + verified treatment."""
    if "image" not in request.files:
        return jsonify({"error": "Missing leaf image file in 'image' form field."}), 400

    file = request.files["image"]
    if not file or not file.filename:
        return jsonify({"error": "No image file selected."}), 400

    language = request.form.get("language", "en").strip().lower()
    if language not in Config.ALLOWED_LANGUAGES:
        language = "en"

    image_bytes = file.read()
    try:
        from backend.agents.crop_disease_agent import run_disease_diagnosis

        result = run_disease_diagnosis(
            image_bytes=image_bytes,
            filename=file.filename,
            language=language,
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except FileNotFoundError as exc:
        return jsonify({"error": str(exc)}), 503

    db = get_db()
    now = datetime.now(timezone.utc)
    user_id = g.current_user["user_id"] if g.current_user else None

    pred_doc = {
        "user_id": user_id,
        "filename": Path(file.filename).name,
        "language": language,
        "model_name": result["model_name"],
        "raw_label": result["raw_label"],
        "crop": result["crop"],
        "disease": result["disease"],
        "confidence": result["confidence"],
        "low_confidence": result["low_confidence"],
        "is_unknown_or_unsupported": result["is_unknown_or_unsupported"],
        "warning": result["warning"],
        "top_predictions": result["top_predictions"],
        "treatment": result["treatment"],
        "explanation": result["explanation"],
        "created_at": now,
    }
    ins = db.disease_predictions.insert_one(pred_doc)

    db.treatment_recommendations.insert_one(
        {
            "prediction_id": str(ins.inserted_id),
            "user_id": user_id,
            "crop": result["crop"],
            "disease": result["disease"],
            "treatment": result["treatment"],
            "language": language,
            "created_at": now,
        }
    )

    result["prediction_id"] = str(ins.inserted_id)
    result["created_at"] = now.isoformat()
    return jsonify(result)


@disease_bp.get("/history")
@token_required
def disease_history():
    """Return authenticated farmer's past crop disease diagnoses."""
    db = get_db()
    docs = list(
        db.disease_predictions.find({"user_id": g.current_user["user_id"]})
        .sort("created_at", -1)
        .limit(50)
    )
    return jsonify({"history": serialize_doc(docs)})


@disease_bp.get("/report/<prediction_id>")
def download_disease_report(prediction_id: str):
    """Download a PDF report for a stored disease diagnosis."""
    db = get_db()
    try:
        oid = ObjectId(prediction_id)
    except Exception:
        return jsonify({"error": "Invalid prediction ID."}), 400

    doc = db.disease_predictions.find_one({"_id": oid})
    if not doc:
        return jsonify({"error": "Prediction record not found."}), 404

    from backend.utils.pdf_report import generate_disease_report_pdf

    pdf_bytes = generate_disease_report_pdf(doc, doc.get("treatment") or {})
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="KrishiAI_Disease_Report_{prediction_id}.pdf"'
        },
    )
