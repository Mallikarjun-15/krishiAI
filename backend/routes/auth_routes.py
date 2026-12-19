"""Authentication and Farmer Profile routes."""

from __future__ import annotations

from datetime import datetime, timezone
from bson import ObjectId
from flask import Blueprint, g, jsonify, request
from pydantic import ValidationError

from backend.database.mongo import get_db
from backend.database.schemas import FarmerProfileUpdate, LoginRequest, RegisterRequest
from backend.utils.auth import (
    create_access_token,
    hash_password,
    token_required,
    verify_password,
)
from backend.utils.serializers import serialize_doc

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register():
    """Register a new farmer account with hashed password and initial profile."""
    try:
        data = RegisterRequest.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"error": "Validation error", "details": exc.errors()}), 400

    db = get_db()
    if db.users.find_one({"email": data.email}):
        return jsonify({"error": "An account with this email already exists."}), 409

    now = datetime.now(timezone.utc)
    user_doc = {
        "name": data.name.strip(),
        "email": data.email,
        "password_hash": hash_password(data.password),
        "role": "farmer",
        "preferred_language": data.preferred_language,
        "created_at": now,
        "updated_at": now,
    }
    res = db.users.insert_one(user_doc)
    user_id = str(res.inserted_id)

    profile_doc = {
        "user_id": user_id,
        "name": data.name.strip(),
        "email": data.email,
        "phone": data.phone,
        "preferred_language": data.preferred_language,
        "village": "",
        "district": data.district or "",
        "state": data.state or "Karnataka",
        "farm_size_acres": None,
        "soil_type": "",
        "primary_crops": [],
        "irrigation_type": "",
        "created_at": now,
        "updated_at": now,
    }
    db.farmer_profiles.insert_one(profile_doc)

    token = create_access_token(user_id=user_id, email=data.email, role="farmer", name=user_doc["name"])
    return (
        jsonify(
            {
                "access_token": token,
                "user": {
                    "id": user_id,
                    "name": user_doc["name"],
                    "email": user_doc["email"],
                    "role": "farmer",
                    "preferred_language": data.preferred_language,
                },
                "profile": serialize_doc(profile_doc),
            }
        ),
        201,
    )


@auth_bp.post("/login")
def login():
    """Authenticate user with email & password and issue JWT."""
    try:
        data = LoginRequest.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"error": "Validation error", "details": exc.errors()}), 400

    db = get_db()
    user = db.users.find_one({"email": data.email})
    if not user or not verify_password(data.password, user.get("password_hash", "")):
        return jsonify({"error": "Invalid email or password."}), 401

    user_id = str(user["_id"])
    profile = db.farmer_profiles.find_one({"user_id": user_id})
    token = create_access_token(
        user_id=user_id,
        email=user["email"],
        role=user.get("role", "farmer"),
        name=user.get("name", ""),
    )

    return jsonify(
        {
            "access_token": token,
            "user": {
                "id": user_id,
                "name": user.get("name", ""),
                "email": user["email"],
                "role": user.get("role", "farmer"),
                "preferred_language": user.get("preferred_language", "en"),
            },
            "profile": serialize_doc(profile) if profile else None,
        }
    )


@auth_bp.get("/me")
@token_required
def get_me():
    """Return authenticated user account and farmer profile."""
    db = get_db()
    user_id = g.current_user["user_id"]
    user = db.users.find_one({"_id": ObjectId(user_id)}, {"password_hash": 0})
    if not user:
        return jsonify({"error": "User not found."}), 404
    profile = db.farmer_profiles.find_one({"user_id": user_id})
    return jsonify({"user": serialize_doc(user), "profile": serialize_doc(profile)})


@auth_bp.put("/profile")
@token_required
def update_profile():
    """Update authenticated farmer's profile fields."""
    try:
        payload = FarmerProfileUpdate.model_validate(request.get_json(force=True, silent=True) or {})
    except ValidationError as exc:
        return jsonify({"error": "Validation error", "details": exc.errors()}), 400

    db = get_db()
    user_id = g.current_user["user_id"]
    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    updates["updated_at"] = datetime.now(timezone.utc)

    db.farmer_profiles.update_one({"user_id": user_id}, {"$set": updates}, upsert=True)

    user_updates = {}
    if "name" in updates:
        user_updates["name"] = updates["name"]
    if "preferred_language" in updates:
        user_updates["preferred_language"] = updates["preferred_language"]
    if user_updates:
        user_updates["updated_at"] = updates["updated_at"]
        db.users.update_one({"_id": ObjectId(user_id)}, {"$set": user_updates})

    profile = db.farmer_profiles.find_one({"user_id": user_id})
    return jsonify({"message": "Profile updated successfully.", "profile": serialize_doc(profile)})
