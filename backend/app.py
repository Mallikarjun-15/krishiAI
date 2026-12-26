"""KrishiAI Flask Application Factory and REST API entry point."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from flask import Flask, jsonify
from flask_cors import CORS

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.agents.crop_disease_agent import get_disease_model_info
from backend.agents.soil_crop_agent import get_crop_model_info
from backend.config import Config
from backend.database.mongo import DatabaseError, check_db_health, get_db
from backend.monitoring.notification_service import seed_initial_schemes_and_notifications
from backend.monitoring.scheduler import start_monitoring_scheduler
from backend.routes.auth_routes import auth_bp
from backend.routes.chat_routes import chat_bp
from backend.routes.crop_routes import crop_bp
from backend.routes.disease_routes import disease_bp
from backend.routes.government_routes import gov_bp
from backend.routes.voice_routes import voice_bp
from backend.routes.weather_routes import weather_bp
from backend.services.gemini_service import is_gemini_configured

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def create_app(testing: bool = False, start_scheduler: bool = True) -> Flask:
    """Create and configure the Flask application instance."""
    Config.ensure_directories()
    app = Flask(__name__)
    app.config["TESTING"] = testing
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB max upload

    allowed_origins = [
        origin.strip().rstrip("/")
        for origin in Config.FRONTEND_URL.split(",")
        if origin.strip()
    ]
    for local_origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
        if local_origin not in allowed_origins:
            allowed_origins.append(local_origin)

    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": allowed_origins,
                "supports_credentials": True,
            }
        },
    )

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(disease_bp)
    app.register_blueprint(crop_bp)
    app.register_blueprint(weather_bp)
    app.register_blueprint(gov_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(voice_bp)

    @app.get("/api/health")
    def health_check():
        """Report overall backend, ML models, Gemini, and MongoDB readiness."""
        db_status = check_db_health()
        disease_info = get_disease_model_info()
        crop_info = get_crop_model_info()
        return jsonify(
            {
                "status": "ok",
                "service": "KrishiAI Backend",
                "database": db_status,
                "gemini_configured": is_gemini_configured(),
                "gemini_model": Config.GEMINI_MODEL,
                "models": {
                    "disease_efficientnetb0_ready": disease_info["model_ready"],
                    "crop_random_forest_ready": crop_info["model_ready"],
                },
            }
        )

    @app.errorhandler(DatabaseError)
    def handle_db_error(exc: DatabaseError):
        return jsonify({"error": str(exc)}), 503

    @app.errorhandler(413)
    def handle_file_too_large(_exc):
        return jsonify({"error": "Uploaded file exceeds maximum allowed size."}), 413

    # Seed verified schemes if DB is reachable, and start 8 AM IST scheduler
    if not testing:
        try:
            db = get_db()
            seed_initial_schemes_and_notifications(db)
        except Exception as exc:
            logger.warning("Skipping initial scheme seeding on startup: %s", exc)

        if start_scheduler:
            try:
                start_monitoring_scheduler()
            except Exception as exc:
                logger.warning("Could not start monitoring scheduler: %s", exc)

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="0.0.0.0", port=Config.PORT, debug=Config.FLASK_ENV == "development")
