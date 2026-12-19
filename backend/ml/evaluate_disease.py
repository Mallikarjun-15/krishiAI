"""Evaluate saved EfficientNetB0 crop disease detection model."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import Config

os.environ.setdefault("KERAS_HOME", str(PROJECT_ROOT / ".keras_cache"))

import tensorflow as tf


def evaluate_disease_model() -> dict:
    """Evaluate the saved EfficientNetB0 model on the validation dataset."""
    model_path = Config.DISEASE_MODEL_DIR / "disease_efficientnetb0.keras"
    data_dir = Config.DATASETS_DIR / "plantvillage"

    if not model_path.exists():
        raise FileNotFoundError("Disease model not trained yet. Run backend/ml/train_disease.py first.")

    model = tf.keras.models.load_model(model_path)
    val_ds = tf.keras.utils.image_dataset_from_directory(
        data_dir,
        validation_split=0.2,
        subset="validation",
        seed=42,
        image_size=(224, 224),
        batch_size=32,
        label_mode="categorical",
        shuffle=True,
    )

    y_true = []
    y_pred = []
    for batch_images, batch_labels in val_ds:
        preds = model.predict(batch_images, verbose=0)
        y_true.extend(np.argmax(batch_labels.numpy(), axis=1).tolist())
        y_pred.extend(np.argmax(preds, axis=1).tolist())

    summary = {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision_weighted": round(float(precision_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "recall_weighted": round(float(recall_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "f1_weighted": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
    }

    metrics_file = Config.DISEASE_MODEL_DIR / "disease_metrics.json"
    if metrics_file.exists():
        with open(metrics_file, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        data.update(summary)
        return data
    return summary


if __name__ == "__main__":
    print(json.dumps(evaluate_disease_model(), indent=2))
