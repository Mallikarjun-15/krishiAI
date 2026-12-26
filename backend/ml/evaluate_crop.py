"""Evaluate saved Random Forest crop recommendation model."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import Config
from backend.utils.labels import CROP_FEATURE_COLUMNS as FEATURE_COLUMNS


def evaluate_crop_model() -> dict:
    """Load saved Random Forest model and compute test-set metrics."""
    model_path = Config.CROP_MODEL_DIR / "crop_rf_model.joblib"
    csv_path = Config.DATASETS_DIR / "crop_recommendation" / "Crop_recommendation.csv"

    if not model_path.exists():
        raise FileNotFoundError("Crop model not trained yet. Run backend/ml/train_crop.py first.")

    model = joblib.load(model_path)
    df = pd.read_csv(csv_path)
    X = df[FEATURE_COLUMNS]
    y = df["label"].astype(str).str.strip().str.lower()

    _, X_test, _, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
    y_pred = model.predict(X_test)

    summary = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision_weighted": round(float(precision_score(y_test, y_pred, average="weighted", zero_division=0)), 4),
        "recall_weighted": round(float(recall_score(y_test, y_pred, average="weighted", zero_division=0)), 4),
        "f1_weighted": round(float(f1_score(y_test, y_pred, average="weighted", zero_division=0)), 4),
    }

    metrics_file = Config.CROP_MODEL_DIR / "crop_metrics.json"
    if metrics_file.exists():
        with open(metrics_file, "r", encoding="utf-8") as fh:
            full_metrics = json.load(fh)
        full_metrics.update(summary)
        return full_metrics
    return summary


if __name__ == "__main__":
    print(json.dumps(evaluate_crop_model(), indent=2))
