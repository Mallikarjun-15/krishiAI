"""Train Random Forest Classifier for Soil & Crop Recommendation."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split

matplotlib.use("Agg")
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import Config

FEATURE_COLUMNS = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]


def train_crop_model(
    dataset_path: Path | None = None,
    output_dir: Path | None = None,
    n_estimators: int = 200,
    random_state: int = 42,
) -> dict:
    """Train and evaluate the Random Forest crop recommendation model."""
    Config.ensure_directories()
    csv_path = dataset_path or (Config.DATASETS_DIR / "crop_recommendation" / "Crop_recommendation.csv")
    out_dir = output_dir or Config.CROP_MODEL_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    if not csv_path.exists():
        raise FileNotFoundError(
            f"Crop dataset not found at {csv_path}. Please place Crop_recommendation.csv there."
        )

    df = pd.read_csv(csv_path)
    missing = [col for col in FEATURE_COLUMNS + ["label"] if col not in df.columns]
    if missing:
        raise ValueError(f"Dataset is missing required columns: {missing}")

    X = df[FEATURE_COLUMNS].copy()
    y = df["label"].astype(str).str.strip().str.lower()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=random_state
    )

    model = RandomForestClassifier(
        n_estimators=n_estimators,
        max_depth=18,
        min_samples_split=3,
        min_samples_leaf=1,
        random_state=random_state,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    labels = sorted(y.unique().tolist())

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=random_state)
    cv_scores = cross_val_score(model, X, y, cv=cv, scoring="accuracy")

    acc = float(accuracy_score(y_test, y_pred))
    prec = float(precision_score(y_test, y_pred, average="weighted", zero_division=0))
    rec = float(recall_score(y_test, y_pred, average="weighted", zero_division=0))
    f1 = float(f1_score(y_test, y_pred, average="weighted", zero_division=0))
    report = classification_report(y_test, y_pred, output_dict=True, zero_division=0)
    cm = confusion_matrix(y_test, y_pred, labels=labels)

    feature_importances = {
        feat: round(float(imp), 4) for feat, imp in zip(FEATURE_COLUMNS, model.feature_importances_)
    }

    # Save model & metadata
    joblib.dump(model, out_dir / "crop_rf_model.joblib")
    with open(out_dir / "crop_labels.json", "w", encoding="utf-8") as fh:
        json.dump(labels, fh, indent=2)

    metrics = {
        "model_name": "RandomForestClassifier",
        "dataset_rows": int(len(df)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "num_classes": len(labels),
        "classes": labels,
        "features": FEATURE_COLUMNS,
        "accuracy": round(acc, 4),
        "precision_weighted": round(prec, 4),
        "recall_weighted": round(rec, 4),
        "f1_weighted": round(f1, 4),
        "cv_5fold_mean_accuracy": round(float(np.mean(cv_scores)), 4),
        "cv_5fold_std": round(float(np.std(cv_scores)), 4),
        "feature_importances": feature_importances,
        "per_class_report": report,
        "confusion_matrix": cm.tolist(),
    }
    with open(out_dir / "crop_metrics.json", "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2)

    # Plot Confusion Matrix
    fig, ax = plt.subplots(figsize=(12, 10))
    sns.heatmap(cm, annot=True, fmt="d", cmap="Greens", xticklabels=labels, yticklabels=labels, ax=ax)
    ax.set_title("Random Forest Crop Recommendation — Confusion Matrix")
    ax.set_xlabel("Predicted Crop")
    ax.set_ylabel("Actual Crop")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    fig.savefig(out_dir / "confusion_matrix.png", dpi=150)
    plt.close(fig)

    # Plot Feature Importance
    fig2, ax2 = plt.subplots(figsize=(8, 4.5))
    sorted_items = sorted(feature_importances.items(), key=lambda x: x[1])
    ax2.barh([k for k, _ in sorted_items], [v for _, v in sorted_items], color="#256c46")
    ax2.set_title("Crop Recommendation Feature Importances")
    ax2.set_xlabel("Importance Score")
    plt.tight_layout()
    fig2.savefig(out_dir / "feature_importance.png", dpi=150)
    plt.close(fig2)

    print(
        f"Crop RandomForest trained: accuracy={acc:.4f}, f1={f1:.4f}, "
        f"cv_mean={np.mean(cv_scores):.4f} across {len(labels)} crops."
    )
    return metrics


if __name__ == "__main__":
    train_crop_model()
