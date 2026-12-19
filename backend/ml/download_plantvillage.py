"""Download real PlantVillage leaf disease images from spMohanty/PlantVillage-Dataset."""

from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import requests

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import Config

SELECTED_PLANTVILLAGE_CLASSES = [
    "Tomato___Early_blight",
    "Tomato___Late_blight",
    "Tomato___Bacterial_spot",
    "Tomato___Septoria_leaf_spot",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    "Tomato___healthy",
    "Potato___Early_blight",
    "Potato___Late_blight",
    "Potato___healthy",
    "Corn_(maize)___Common_rust_",
    "Corn_(maize)___Northern_Leaf_Blight",
    "Corn_(maize)___healthy",
    "Pepper,_bell___Bacterial_spot",
    "Pepper,_bell___healthy",
    "Grape___Black_rot",
    "Grape___healthy",
]

CONTENTS_API_BASE = "https://api.github.com/repos/spMohanty/PlantVillage-Dataset/contents/raw/color/"


def _download_url(download_url: str, dest_file: Path, session: requests.Session) -> bool:
    if dest_file.exists() and dest_file.stat().st_size > 1024:
        return True
    try:
        resp = session.get(download_url, timeout=20)
        if resp.status_code == 200 and len(resp.content) > 1024:
            dest_file.write_bytes(resp.content)
            return True
    except Exception:
        return False
    return False


def download_plantvillage_subset(
    images_per_class: int = 120,
    max_workers: int = 16,
    target_dir: Path | None = None,
) -> dict[str, int]:
    """Fetch real labelled PlantVillage color leaf images for all selected classes."""
    out_root = target_dir or (Config.DATASETS_DIR / "plantvillage")
    out_root.mkdir(parents=True, exist_ok=True)

    session = requests.Session()
    session.headers.update({"User-Agent": "KrishiAI-Dataset-Downloader/1.0"})

    counts: dict[str, int] = {}
    futures = []

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        for cls_name in SELECTED_PLANTVILLAGE_CLASSES:
            cls_dir = out_root / cls_name
            cls_dir.mkdir(parents=True, exist_ok=True)

            existing = [
                p for p in cls_dir.iterdir()
                if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png") and p.stat().st_size > 1024
            ]
            if len(existing) >= images_per_class:
                counts[cls_name] = len(existing)
                continue

            api_url = CONTENTS_API_BASE + quote(cls_name)
            resp = session.get(api_url, timeout=30)
            resp.raise_for_status()
            items = [
                item for item in resp.json()
                if item.get("type") == "file"
                and item.get("name", "").lower().endswith((".jpg", ".jpeg", ".png"))
                and item.get("download_url")
            ]
            chosen = items[:images_per_class]
            for idx, item in enumerate(chosen):
                ext = Path(item["name"]).suffix.lower() or ".jpg"
                dest = cls_dir / f"{idx:04d}{ext}"
                futures.append((cls_name, pool.submit(_download_url, item["download_url"], dest, session)))

        for cls_name, fut in futures:
            if fut.result():
                counts[cls_name] = counts.get(cls_name, 0) + 1

    # Recount actual files on disk for accuracy
    final_counts: dict[str, int] = {}
    for cls_name in SELECTED_PLANTVILLAGE_CLASSES:
        cls_dir = out_root / cls_name
        if cls_dir.exists():
            final_counts[cls_name] = len(
                [p for p in cls_dir.iterdir() if p.is_file() and p.stat().st_size > 1024]
            )

    manifest = {
        "source": "spMohanty/PlantVillage-Dataset (raw/color)",
        "classes": final_counts,
        "total_images": sum(final_counts.values()),
    }
    with open(out_root / "manifest.json", "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    print(f"Prepared {manifest['total_images']} PlantVillage images across {len(final_counts)} classes.")
    return final_counts


if __name__ == "__main__":
    download_plantvillage_subset()
