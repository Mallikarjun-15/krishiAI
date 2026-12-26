"""Shared crop disease label formatting and image size constants."""

from __future__ import annotations

IMAGE_SIZE = (224, 224)
CROP_FEATURE_COLUMNS = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]


def parse_class_label(raw_label: str) -> tuple[str, str]:
    """Convert PlantVillage directory name into human-readable (crop, disease)."""
    if "___" in raw_label:
        crop_part, disease_part = raw_label.split("___", 1)
    else:
        crop_part, disease_part = raw_label, "Unknown"
    crop_clean = crop_part.replace("_", " ").replace(",", "").strip()
    disease_clean = disease_part.replace("_", " ").strip()
    if disease_clean.lower() == "healthy":
        disease_clean = "Healthy"
    return crop_clean, disease_clean
