"""Pydantic validation schemas for KrishiAI API endpoints."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


SupportedLanguage = Literal["en", "hi", "kn"]


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=8, max_length=128)
    phone: Optional[str] = Field(default=None, max_length=20)
    preferred_language: SupportedLanguage = "en"
    district: Optional[str] = Field(default=None, max_length=100)
    state: Optional[str] = Field(default="Karnataka", max_length=100)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Invalid email address format.")
        return cleaned


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class FarmerProfileUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=20)
    preferred_language: Optional[SupportedLanguage] = None
    village: Optional[str] = Field(default=None, max_length=100)
    district: Optional[str] = Field(default=None, max_length=100)
    state: Optional[str] = Field(default=None, max_length=100)
    farm_size_acres: Optional[float] = Field(default=None, ge=0, le=10000)
    soil_type: Optional[str] = Field(default=None, max_length=60)
    primary_crops: Optional[list[str]] = None
    irrigation_type: Optional[str] = Field(default=None, max_length=60)


class SoilRecommendationRequest(BaseModel):
    N: float = Field(..., ge=0, le=300, description="Nitrogen (kg/ha)")
    P: float = Field(..., ge=0, le=300, description="Phosphorus (kg/ha)")
    K: float = Field(..., ge=0, le=400, description="Potassium (kg/ha)")
    ph: float = Field(..., ge=0.0, le=14.0, description="Soil pH")
    temperature: float = Field(..., ge=-10.0, le=60.0, description="Temperature in °C")
    humidity: float = Field(..., ge=0.0, le=100.0, description="Relative humidity %")
    rainfall: float = Field(..., ge=0.0, le=5000.0, description="Rainfall in mm")
    language: SupportedLanguage = "en"


class WeatherRequest(BaseModel):
    location: Optional[str] = Field(default=None, max_length=120)
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    language: SupportedLanguage = "en"


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: Optional[str] = Field(default=None, max_length=100)
    language: Optional[SupportedLanguage] = None
    soil_params: Optional[SoilRecommendationRequest] = None
    location: Optional[str] = Field(default=None, max_length=120)
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)


class SchemeQueryRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000)
    language: SupportedLanguage = "en"


class MonitoringToggleRequest(BaseModel):
    enabled: bool
