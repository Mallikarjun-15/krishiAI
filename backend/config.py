"""Central configuration for KrishiAI backend."""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent

# Load environment variables from project root .env if present
load_dotenv(PROJECT_ROOT / ".env")

# Ensure Keras cache stays inside project workspace when running in restricted sandboxes
KERAS_CACHE_DIR = PROJECT_ROOT / ".keras_cache"
os.environ.setdefault("KERAS_HOME", str(KERAS_CACHE_DIR))


class Config:
    """Application settings loaded from environment variables."""

    BASE_DIR: Path = PROJECT_ROOT
    BACKEND_DIR: Path = BACKEND_DIR
    DATASETS_DIR: Path = PROJECT_ROOT / "datasets"
    MODELS_DIR: Path = BACKEND_DIR / "models"
    DISEASE_MODEL_DIR: Path = MODELS_DIR / "disease_model"
    CROP_MODEL_DIR: Path = MODELS_DIR / "crop_model"
    UPLOADS_DIR: Path = BACKEND_DIR / "uploads"
    AUDIO_CACHE_DIR: Path = BACKEND_DIR / "audio_cache"
    DOCS_DIR: Path = PROJECT_ROOT / "docs"

    # Gemini API
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
    GEMINI_PRO_MODEL: str = os.getenv("GEMINI_PRO_MODEL", "gemini-3.5-flash").strip() or "gemini-3.5-flash"
    GEMINI_EMBEDDING_MODEL: str = (
        os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001").strip() or "gemini-embedding-001"
    )
    LOCAL_EMBEDDING_MODEL: str = (
        os.getenv("LOCAL_EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2").strip()
        or "paraphrase-multilingual-MiniLM-L12-v2"
    )

    # MongoDB Atlas
    MONGODB_URI: str = os.getenv("MONGODB_URI", "").strip()
    MONGODB_DB_NAME: str = os.getenv("MONGODB_DB_NAME", "krishiai").strip() or "krishiai"
    USE_MONGOMOCK: bool = os.getenv("USE_MONGOMOCK", "false").lower() == "true"

    # Security / JWT
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "dev-insecure-change-in-production")
    JWT_EXPIRY_HOURS: int = int(os.getenv("JWT_EXPIRY_HOURS", "24"))

    # External APIs
    WEATHER_API_BASE_URL: str = (
        os.getenv("WEATHER_API_BASE_URL", "https://api.open-meteo.com/v1").strip().rstrip("/")
    )
    GEOCODING_API_BASE_URL: str = (
        os.getenv("GEOCODING_API_BASE_URL", "https://geocoding-api.open-meteo.com/v1").strip().rstrip("/")
    )

    # Voice
    WHISPER_MODEL: str = os.getenv("WHISPER_MODEL", "base").strip() or "base"
    TTS_LANGUAGE_FALLBACK: str = os.getenv("TTS_LANGUAGE_FALLBACK", "en").strip() or "en"

    # URLs & Server
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:5173").strip()
    BACKEND_URL: str = os.getenv("BACKEND_URL", "http://localhost:5000").strip()
    PORT: int = int(os.getenv("PORT", "5000"))
    FLASK_ENV: str = os.getenv("FLASK_ENV", "development")

    # Monitoring Scheduler (8:00 AM IST default)
    ENABLE_MONITORING_SCHEDULER: bool = (
        os.getenv("ENABLE_MONITORING_SCHEDULER", "true").lower() == "true"
    )
    MONITOR_CRON_HOUR: int = int(os.getenv("MONITOR_CRON_HOUR", "8"))
    MONITOR_CRON_MINUTE: int = int(os.getenv("MONITOR_CRON_MINUTE", "0"))
    MONITOR_TIMEZONE: str = os.getenv("MONITOR_TIMEZONE", "Asia/Kolkata").strip() or "Asia/Kolkata"

    # ChromaDB Vector Store
    CHROMA_PERSIST_DIR: str = str(
        (PROJECT_ROOT / os.getenv("CHROMA_PERSIST_DIR", "backend/rag/chroma_db")).resolve()
    )

    # Upload Limits
    MAX_IMAGE_SIZE_BYTES: int = 10 * 1024 * 1024  # 10 MB
    ALLOWED_IMAGE_EXTENSIONS: tuple[str, ...] = (".jpg", ".jpeg", ".png", ".webp")
    ALLOWED_LANGUAGES: tuple[str, ...] = ("en", "hi", "kn")

    @classmethod
    def ensure_directories(cls) -> None:
        """Create required runtime directories if they do not exist."""
        for directory in (
            cls.DATASETS_DIR,
            cls.MODELS_DIR,
            cls.DISEASE_MODEL_DIR,
            cls.CROP_MODEL_DIR,
            cls.UPLOADS_DIR,
            cls.AUDIO_CACHE_DIR,
            Path(cls.CHROMA_PERSIST_DIR),
            KERAS_CACHE_DIR,
        ):
            directory.mkdir(parents=True, exist_ok=True)
