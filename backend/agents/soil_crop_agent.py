"""Agent 3: Soil & Crop Recommendation Agent (Random Forest Classifier)."""

from __future__ import annotations

import json
from typing import Any, Optional

import joblib
import numpy as np
import pandas as pd

from backend.config import Config
from backend.services.gemini_service import generate_grounded_farmer_response
from backend.services.treatment_service import get_crop_cultivation_info
from backend.utils.labels import CROP_FEATURE_COLUMNS as FEATURE_COLUMNS

_crop_model = None
_crop_labels: Optional[list[str]] = None


def get_crop_model_info() -> dict[str, Any]:
    """Return Random Forest model status, supported crops, and evaluation metrics."""
    metrics_path = Config.CROP_MODEL_DIR / "crop_metrics.json"
    labels_path = Config.CROP_MODEL_DIR / "crop_labels.json"

    info: dict[str, Any] = {
        "model_ready": (Config.CROP_MODEL_DIR / "crop_rf_model.joblib").exists(),
        "supported_crops": [],
        "metrics": None,
    }
    if labels_path.exists():
        with open(labels_path, "r", encoding="utf-8") as fh:
            info["supported_crops"] = json.load(fh)
    if metrics_path.exists():
        with open(metrics_path, "r", encoding="utf-8") as fh:
            info["metrics"] = json.load(fh)
    return info


def _load_crop_model():
    global _crop_model, _crop_labels
    model_path = Config.CROP_MODEL_DIR / "crop_rf_model.joblib"
    if not model_path.exists():
        raise FileNotFoundError(
            "Trained Random Forest crop model not found. Run backend/ml/train_crop.py first."
        )
    if _crop_model is None:
        _crop_model = joblib.load(model_path)
    _crop_labels = [str(c) for c in _crop_model.classes_]
    return _crop_model, _crop_labels


def run_soil_crop_agent(soil_params: dict[str, Any], language: str = "en") -> dict[str, Any]:
    """Predict indicative suitable crops from NPK, pH, temperature, humidity, and rainfall."""
    model, classes = _load_crop_model()

    row = {
        "N": float(soil_params["N"]),
        "P": float(soil_params["P"]),
        "K": float(soil_params["K"]),
        "temperature": float(soil_params["temperature"]),
        "humidity": float(soil_params["humidity"]),
        "ph": float(soil_params["ph"]),
        "rainfall": float(soil_params["rainfall"]),
    }
    df = pd.DataFrame([row], columns=FEATURE_COLUMNS)
    probs = model.predict_proba(df)[0]
    top_indices = np.argsort(probs)[::-1][:3]

    top_crops = []
    for idx in top_indices:
        crop_name = classes[int(idx)]
        top_crops.append(
            {
                "crop": crop_name,
                "probability": round(float(probs[int(idx)]), 4),
                "cultivation_guide": get_crop_cultivation_info(crop_name),
            }
        )

    primary = top_crops[0]
    disclaimer = (
        "Indicative model recommendation only — not a guarantee. Validate crop choice against local "
        "irrigation water availability, seasonal climate, market demand, and regional KVK expert advice."
    )

    result: dict[str, Any] = {
        "model_name": "RandomForestClassifier",
        "inputs": row,
        "recommended_crop": primary["crop"],
        "confidence": primary["probability"],
        "top_crops": top_crops,
        "cultivation_guide": primary["cultivation_guide"],
        "disclaimer": disclaimer,
        "supported_crops_count": len(classes),
    }

    explanation = generate_grounded_farmer_response(
        user_message=(
            f"Explain why {primary['crop']} (and alternatives {[c['crop'] for c in top_crops[1:]]}) "
            f"fit these soil/weather inputs {row}, noting this is indicative and local water/market/expert validation is required."
        ),
        language=language,
        agent_outputs={"soil_crop": result},
        retrieved_docs=[],
    )
    result["explanation"] = explanation["text"]
    result["ai_generated"] = explanation["ai_generated"]
    return result
