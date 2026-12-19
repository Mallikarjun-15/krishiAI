"""Train EfficientNetB0 transfer-learning model for Crop Disease Classification."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import matplotlib
import numpy as np
import seaborn as sns
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

matplotlib.use("Agg")
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import Config
from backend.utils.labels import IMAGE_SIZE, parse_class_label

os.environ.setdefault("KERAS_HOME", str(PROJECT_ROOT / ".keras_cache"))

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

BATCH_SIZE = 32


def train_disease_model(
    dataset_dir: Path | None = None,
    output_dir: Path | None = None,
    epochs: int = 8,
    fine_tune_epochs: int = 4,
    seed: int = 42,
) -> dict:
    """Train EfficientNetB0 with transfer learning and evaluate on validation split."""
    Config.ensure_directories()
    data_dir = dataset_dir or (Config.DATASETS_DIR / "plantvillage")
    out_dir = output_dir or Config.DISEASE_MODEL_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    if not data_dir.exists() or not any(p.is_dir() for p in data_dir.iterdir()):
        raise FileNotFoundError(
            f"PlantVillage image directory not found at {data_dir}. "
            "Run backend/ml/download_plantvillage.py first."
        )

    train_ds = tf.keras.utils.image_dataset_from_directory(
        data_dir,
        validation_split=0.2,
        subset="training",
        seed=seed,
        image_size=IMAGE_SIZE,
        batch_size=BATCH_SIZE,
        label_mode="categorical",
    )
    val_ds = tf.keras.utils.image_dataset_from_directory(
        data_dir,
        validation_split=0.2,
        subset="validation",
        seed=seed,
        image_size=IMAGE_SIZE,
        batch_size=BATCH_SIZE,
        label_mode="categorical",
        shuffle=True,
    )

    class_names = list(train_ds.class_names)
    num_classes = len(class_names)

    autotune = tf.data.AUTOTUNE
    train_ds = train_ds.prefetch(buffer_size=autotune)
    val_ds = val_ds.prefetch(buffer_size=autotune)

    data_augmentation = keras.Sequential(
        [
            layers.RandomFlip("horizontal_and_vertical"),
            layers.RandomRotation(0.15),
            layers.RandomZoom(0.1),
            layers.RandomContrast(0.1),
        ],
        name="leaf_augmentation",
    )

    base_model = tf.keras.applications.EfficientNetB0(
        include_top=False,
        weights="imagenet",
        input_shape=(*IMAGE_SIZE, 3),
    )
    base_model.trainable = False

    inputs = keras.Input(shape=(*IMAGE_SIZE, 3), name="leaf_image")
    x = data_augmentation(inputs)
    x = base_model(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.BatchNormalization()(x)
    x = layers.Dropout(0.35)(x)
    x = layers.Dense(256, activation="relu")(x)
    x = layers.Dropout(0.25)(x)
    outputs = layers.Dense(num_classes, activation="softmax", name="disease_probabilities")(x)

    model = keras.Model(inputs, outputs, name="KrishiAI_EfficientNetB0")
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=1e-3),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )

    callbacks = [
        keras.callbacks.EarlyStopping(
            monitor="val_accuracy", patience=3, restore_best_weights=True
        ),
        keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss", factor=0.5, patience=2, min_lr=1e-6
        ),
    ]

    print(f"Stage 1: Training EfficientNetB0 head across {num_classes} classes for {epochs} epochs...")
    hist1 = model.fit(train_ds, validation_data=val_ds, epochs=epochs, callbacks=callbacks)

    combined_history = {
        "accuracy": [float(v) for v in hist1.history.get("accuracy", [])],
        "val_accuracy": [float(v) for v in hist1.history.get("val_accuracy", [])],
        "loss": [float(v) for v in hist1.history.get("loss", [])],
        "val_loss": [float(v) for v in hist1.history.get("val_loss", [])],
    }

    if fine_tune_epochs > 0:
        print(f"Stage 2: Fine-tuning top 25 layers of EfficientNetB0 for {fine_tune_epochs} epochs...")
        base_model.trainable = True
        for layer in base_model.layers[:-25]:
            layer.trainable = False
        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=1e-4),
            loss="categorical_crossentropy",
            metrics=["accuracy"],
        )
        hist2 = model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=fine_tune_epochs,
            callbacks=callbacks,
        )
        for key in combined_history:
            combined_history[key].extend([float(v) for v in hist2.history.get(key, [])])

    # Save trained Keras model and class mapping
    model_path = out_dir / "disease_efficientnetb0.keras"
    model.save(model_path)

    class_metadata = []
    for idx, raw_name in enumerate(class_names):
        crop_name, disease_name = parse_class_label(raw_name)
        class_metadata.append(
            {
                "index": idx,
                "raw_label": raw_name,
                "crop": crop_name,
                "disease": disease_name,
            }
        )

    with open(out_dir / "class_indices.json", "w", encoding="utf-8") as fh:
        json.dump({"classes": class_names, "metadata": class_metadata}, fh, indent=2)

    # Evaluate on validation set (iterate once so y_true and y_pred align under shuffle=True)
    y_true_indices = []
    y_pred_indices = []
    for batch_images, batch_labels in val_ds:
        batch_probs = model.predict(batch_images, verbose=0)
        y_true_indices.extend(np.argmax(batch_labels.numpy(), axis=1).tolist())
        y_pred_indices.extend(np.argmax(batch_probs, axis=1).tolist())

    all_label_ids = list(range(num_classes))
    acc = float(accuracy_score(y_true_indices, y_pred_indices))
    prec = float(precision_score(y_true_indices, y_pred_indices, average="weighted", zero_division=0))
    rec = float(recall_score(y_true_indices, y_pred_indices, average="weighted", zero_division=0))
    f1 = float(f1_score(y_true_indices, y_pred_indices, average="weighted", zero_division=0))
    report = classification_report(
        y_true_indices,
        y_pred_indices,
        labels=all_label_ids,
        target_names=class_names,
        output_dict=True,
        zero_division=0,
    )
    cm = confusion_matrix(y_true_indices, y_pred_indices, labels=all_label_ids)

    metrics = {
        "model_name": "EfficientNetB0 (Transfer Learning)",
        "image_size": list(IMAGE_SIZE),
        "num_classes": num_classes,
        "classes": class_names,
        "supported_crops": sorted({m["crop"] for m in class_metadata}),
        "validation_samples": len(y_true_indices),
        "accuracy": round(acc, 4),
        "precision_weighted": round(prec, 4),
        "recall_weighted": round(rec, 4),
        "f1_weighted": round(f1, 4),
        "history": combined_history,
        "per_class_report": report,
        "confusion_matrix": cm.tolist(),
    }
    with open(out_dir / "disease_metrics.json", "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2)

    # Save Training & Validation Curves
    epochs_range = range(1, len(combined_history["accuracy"]) + 1)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5))
    ax1.plot(epochs_range, combined_history["accuracy"], label="Train Accuracy", color="#256c46")
    ax1.plot(epochs_range, combined_history["val_accuracy"], label="Val Accuracy", color="#8bc34a")
    ax1.set_title("EfficientNetB0 Training & Validation Accuracy")
    ax1.set_xlabel("Epoch")
    ax1.set_ylabel("Accuracy")
    ax1.legend()

    ax2.plot(epochs_range, combined_history["loss"], label="Train Loss", color="#143927")
    ax2.plot(epochs_range, combined_history["val_loss"], label="Val Loss", color="#d97706")
    ax2.set_title("EfficientNetB0 Training & Validation Loss")
    ax2.set_xlabel("Epoch")
    ax2.set_ylabel("Loss")
    ax2.legend()

    plt.tight_layout()
    fig.savefig(out_dir / "training_history.png", dpi=150)
    plt.close(fig)

    # Save Confusion Matrix Plot
    short_labels = [f"{parse_class_label(c)[0]} - {parse_class_label(c)[1]}" for c in class_names]
    fig_cm, ax_cm = plt.subplots(figsize=(13, 10))
    sns.heatmap(
        cm,
        annot=True,
        fmt="d",
        cmap="Greens",
        xticklabels=short_labels,
        yticklabels=short_labels,
        ax=ax_cm,
    )
    ax_cm.set_title("EfficientNetB0 Crop Disease Detection — Confusion Matrix")
    ax_cm.set_xlabel("Predicted Class")
    ax_cm.set_ylabel("Actual Class")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    fig_cm.savefig(out_dir / "confusion_matrix.png", dpi=150)
    plt.close(fig_cm)

    print(
        f"Disease EfficientNetB0 trained: accuracy={acc:.4f}, precision={prec:.4f}, "
        f"recall={rec:.4f}, f1={f1:.4f} across {num_classes} classes."
    )
    return metrics


if __name__ == "__main__":
    train_disease_model()
