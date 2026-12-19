"""Agent 1: Crop Disease Detection (EfficientNetB0) & Verified Treatment Recommendation Agent."""

from __future__ import annotations

import io
import json
import math
import os
from pathlib import Path
from typing import Any, Optional

import numpy as np
from PIL import Image, UnidentifiedImageError

from backend.config import Config
from backend.utils.labels import IMAGE_SIZE, parse_class_label
from backend.services.gemini_service import generate_grounded_farmer_response
from backend.services.treatment_service import get_treatment_for_prediction

os.environ.setdefault("KERAS_HOME", str(Config.BASE_DIR / ".keras_cache"))

_disease_model = None
_class_metadata: Optional[list[dict[str, Any]]] = None
_class_names: Optional[list[str]] = None

LOW_CONFIDENCE_THRESHOLD = 0.60
UNKNOWN_CONFIDENCE_THRESHOLD = 0.35
UNKNOWN_ENTROPY_THRESHOLD = 0.78


def get_disease_model_info() -> dict[str, Any]:
    """Return trained model metrics and exact supported crops/diseases."""
    metrics_path = Config.DISEASE_MODEL_DIR / "disease_metrics.json"
    class_path = Config.DISEASE_MODEL_DIR / "class_indices.json"

    info: dict[str, Any] = {
        "model_ready": (Config.DISEASE_MODEL_DIR / "disease_efficientnetb0.keras").exists(),
        "supported_classes": [],
        "supported_crops": [],
        "metrics": None,
    }
    if class_path.exists():
        with open(class_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        info["supported_classes"] = data.get("metadata", [])
        info["supported_crops"] = sorted({m["crop"] for m in info["supported_classes"]})
    if metrics_path.exists():
        with open(metrics_path, "r", encoding="utf-8") as fh:
            info["metrics"] = json.load(fh)
    return info


def _load_disease_artifacts():
    global _disease_model, _class_metadata, _class_names
    model_path = Config.DISEASE_MODEL_DIR / "disease_efficientnetb0.keras"
    class_path = Config.DISEASE_MODEL_DIR / "class_indices.json"

    if not model_path.exists() or not class_path.exists():
        raise FileNotFoundError(
            "Trained EfficientNetB0 disease model artifacts not found. "
            "Run backend/ml/train_disease.py first."
        )

    if _disease_model is None:
        import tensorflow as tf

        _disease_model = tf.keras.models.load_model(model_path)

    if _class_names is None or _class_metadata is None:
        with open(class_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        _class_names = data["classes"]
        _class_metadata = data.get("metadata") or [
            {
                "index": i,
                "raw_label": name,
                "crop": parse_class_label(name)[0],
                "disease": parse_class_label(name)[1],
            }
            for i, name in enumerate(_class_names)
        ]

    return _disease_model, _class_names, _class_metadata


def validate_and_preprocess_image(image_bytes: bytes, filename: str = "leaf.jpg") -> np.ndarray:
    """Validate file size, extension, and image integrity; resize to 224x224 RGB tensor."""
    if not image_bytes:
        raise ValueError("Uploaded image file is empty.")
    if len(image_bytes) > Config.MAX_IMAGE_SIZE_BYTES:
        raise ValueError("Image exceeds the maximum 10 MB size limit.")

    ext = Path(filename or "leaf.jpg").suffix.lower()
    if ext and ext not in Config.ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError(
            f"Unsupported image format '{ext}'. Allowed formats: {', '.join(Config.ALLOWED_IMAGE_EXTENSIONS)}"
        )

    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            img.verify()
        with Image.open(io.BytesIO(image_bytes)) as img:
            rgb_img = img.convert("RGB")
            resized = rgb_img.resize(IMAGE_SIZE, Image.Resampling.BILINEAR)
            arr = np.asarray(resized, dtype=np.float32)
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError(f"Invalid or corrupted image file: {exc}") from exc

    return np.expand_dims(arr, axis=0)


def run_disease_diagnosis(
    image_bytes: bytes,
    filename: str = "leaf.jpg",
    language: str = "en",
) -> dict[str, Any]:
    """Run EfficientNetB0 disease inference and build verified multilingual treatment guidance."""
    batch = validate_and_preprocess_image(image_bytes, filename)
    model, class_names, class_metadata = _load_disease_artifacts()

    probs = model.predict(batch, verbose=0)[0]
    probs = np.clip(probs.astype(float), 1e-12, 1.0)
    probs = probs / float(np.sum(probs))

    top_indices = np.argsort(probs)[::-1][:3]
    top_idx = int(top_indices[0])
    confidence = float(probs[top_idx])

    # Normalized Shannon entropy in [0, 1] to flag ambiguous/unknown inputs
    num_classes = len(class_names)
    entropy = -float(np.sum(probs * np.log(probs)))
    max_entropy = math.log(num_classes) if num_classes > 1 else 1.0
    norm_entropy = entropy / max_entropy

    top_predictions = []
    for idx in top_indices:
        meta = class_metadata[int(idx)]
        top_predictions.append(
            {
                "raw_label": meta["raw_label"],
                "crop": meta["crop"],
                "disease": meta["disease"],
                "confidence": round(float(probs[int(idx)]), 4),
            }
        )

    best_meta = class_metadata[top_idx]
    supported_crops = sorted({m["crop"] for m in class_metadata})

    is_unknown = confidence < UNKNOWN_CONFIDENCE_THRESHOLD or norm_entropy > UNKNOWN_ENTROPY_THRESHOLD
    low_confidence = confidence < LOW_CONFIDENCE_THRESHOLD

    warning: Optional[str] = None
    if is_unknown:
        warning = (
            "Unknown or unsupported image: confidence is too low or the photo does not clearly match any "
            f"supported leaf class ({', '.join(supported_crops)}). Please upload a close-up, well-lit "
            "leaf photo on a plain background, or consult a local agriculture specialist."
        )
    elif low_confidence:
        warning = (
            f"Low prediction confidence ({confidence * 100:.1f}%). Please verify visually with another "
            "clear leaf photo or consult your local Krishi Vigyan Kendra (KVK) before taking action."
        )

    treatment = (
        get_treatment_for_prediction(best_meta["raw_label"])
        if not is_unknown
        else {
            "crop": "Uncertain / Unsupported",
            "disease": "Low confidence match",
            "pathogen": "Not confirmed",
            "description": "The uploaded image could not be reliably matched to a supported crop leaf disease.",
            "symptoms": [],
            "prevention": ["Capture a sharp, well-lit image showing a single leaf against a neutral background."],
            "cultural_biological_control": [],
            "organic_treatments": [],
            "chemical_control": ["Do not apply any chemical treatment until disease is confirmed by an expert."],
            "safety_precautions": ["Never spray unverified pesticides."],
            "expert_consultation": "Visit your nearest Krishi Vigyan Kendra (KVK) or agricultural extension officer.",
        }
    )

    result_payload: dict[str, Any] = {
        "model_name": "EfficientNetB0",
        "raw_label": best_meta["raw_label"],
        "crop": "Unknown / Unsupported" if is_unknown else best_meta["crop"],
        "disease": "Unrecognized condition" if is_unknown else best_meta["disease"],
        "confidence": round(confidence, 4),
        "normalized_entropy": round(norm_entropy, 4),
        "low_confidence": low_confidence,
        "is_unknown_or_unsupported": is_unknown,
        "warning": warning,
        "top_predictions": top_predictions,
        "supported_crops": supported_crops,
        "treatment": treatment,
    }

    explanation = generate_grounded_farmer_response(
        user_message=(
            f"Explain the diagnosis ({result_payload['crop']} - {result_payload['disease']}, "
            f"confidence {confidence*100:.1f}%) and verified treatment precautions in simple farmer-friendly language."
        ),
        language=language,
        agent_outputs={"disease": result_payload},
        retrieved_docs=[],
    )
    result_payload["explanation"] = explanation["text"]
    result_payload["ai_generated"] = explanation["ai_generated"]
    return result_payload
