"""Database seed script for initial verified government schemes and admin bootstrap."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.database.mongo import get_db
from backend.monitoring.notification_service import seed_initial_schemes_and_notifications
from backend.rag.vector_store import ensure_vector_store_populated
from backend.utils.auth import hash_password


def seed_all(admin_email: str | None = None, admin_password: str | None = None) -> None:
    """Populate verified schemes in MongoDB & ChromaDB and optionally create an admin user."""
    db = get_db()
    seed_initial_schemes_and_notifications(db)
    chunks = ensure_vector_store_populated()
    print(f"Seeded verified schemes in MongoDB and ChromaDB ({chunks} vector chunks).")

    if admin_email and admin_password:
        now = datetime.now(timezone.utc)
        email = admin_email.strip().lower()
        existing = db.users.find_one({"email": email})
        if existing:
            db.users.update_one({"_id": existing["_id"]}, {"$set": {"role": "admin", "updated_at": now}})
            print(f"Updated existing user '{email}' to admin role.")
        else:
            res = db.users.insert_one(
                {
                    "name": "KrishiAI Administrator",
                    "email": email,
                    "password_hash": hash_password(admin_password),
                    "role": "admin",
                    "preferred_language": "en",
                    "created_at": now,
                    "updated_at": now,
                }
            )
            db.farmer_profiles.insert_one(
                {
                    "user_id": str(res.inserted_id),
                    "name": "KrishiAI Administrator",
                    "email": email,
                    "preferred_language": "en",
                    "state": "Karnataka",
                    "created_at": now,
                    "updated_at": now,
                }
            )
            print(f"Created admin account '{email}'.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed KrishiAI MongoDB and ChromaDB")
    parser.add_argument("--admin-email", default=os.getenv("ADMIN_EMAIL"))
    parser.add_argument("--admin-password", default=os.getenv("ADMIN_PASSWORD"))
    args = parser.parse_args()
    seed_all(admin_email=args.admin_email, admin_password=args.admin_password)
