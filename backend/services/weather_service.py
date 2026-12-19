"""Real-time Weather Intelligence service using Open-Meteo API."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

import requests

from backend.config import Config

# WMO Weather interpretation codes (Open-Meteo standard)
WMO_WEATHER_CODES: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snow fall",
    73: "Moderate snow fall",
    75: "Heavy snow fall",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


class WeatherServiceError(RuntimeError):
    """Raised when geocoding or Open-Meteo API fails."""


def geocode_location(location_name: str) -> dict[str, Any]:
    """Resolve a village, city, or district name to coordinates via Open-Meteo Geocoding API."""
    cleaned = location_name.strip()
    if not cleaned:
        raise WeatherServiceError("Location name cannot be empty.")

    url = f"{Config.GEOCODING_API_BASE_URL}/search"
    try:
        resp = requests.get(
            url,
            params={"name": cleaned, "count": 5, "language": "en", "format": "json"},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as exc:
        raise WeatherServiceError(f"Geocoding API request failed: {exc}") from exc

    results = data.get("results") or []
    if not results:
        raise WeatherServiceError(
            f"Could not find coordinates for '{cleaned}'. Try entering the nearest town or district."
        )

    # Prefer Indian matches when ambiguous
    chosen = next((r for r in results if r.get("country_code") == "IN"), results[0])
    display_parts = [chosen.get("name"), chosen.get("admin1"), chosen.get("country")]
    display_name = ", ".join(p for p in display_parts if p)

    return {
        "name": chosen.get("name", cleaned),
        "display_name": display_name,
        "latitude": float(chosen["latitude"]),
        "longitude": float(chosen["longitude"]),
        "timezone": chosen.get("timezone", "Asia/Kolkata"),
    }


def fetch_real_weather(
    location: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
) -> dict[str, Any]:
    """Fetch real current conditions and 7-day forecast from Open-Meteo. Never fabricates data."""
    resolved_name = location.strip() if location else None

    if latitude is None or longitude is None:
        if not resolved_name:
            raise WeatherServiceError("Provide either a location name or GPS latitude/longitude.")
        geo = geocode_location(resolved_name)
        latitude = geo["latitude"]
        longitude = geo["longitude"]
        resolved_name = geo["display_name"]
    elif not resolved_name:
        resolved_name = f"GPS ({latitude:.4f}, {longitude:.4f})"

    forecast_url = f"{Config.WEATHER_API_BASE_URL}/forecast"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,relative_humidity_2m,precipitation,rain,weather_code,wind_speed_10m",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max",
        "timezone": "auto",
        "forecast_days": 7,
    }

    try:
        resp = requests.get(forecast_url, params=params, timeout=12)
        resp.raise_for_status()
        payload = resp.json()
    except requests.RequestException as exc:
        raise WeatherServiceError(f"Open-Meteo Weather API unavailable: {exc}") from exc

    current = payload.get("current") or {}
    daily = payload.get("daily") or {}
    if not current:
        raise WeatherServiceError("Open-Meteo returned an empty current weather payload.")

    weather_code = int(current.get("weather_code", 0))
    condition = WMO_WEATHER_CODES.get(weather_code, f"Weather code {weather_code}")

    forecast_days = []
    dates = daily.get("time") or []
    for idx, day_str in enumerate(dates):
        d_code = int((daily.get("weather_code") or [0])[idx]) if idx < len(daily.get("weather_code") or []) else 0
        forecast_days.append(
            {
                "date": day_str,
                "condition": WMO_WEATHER_CODES.get(d_code, f"Code {d_code}"),
                "temp_max_c": (daily.get("temperature_2m_max") or [None])[idx],
                "temp_min_c": (daily.get("temperature_2m_min") or [None])[idx],
                "precipitation_mm": (daily.get("precipitation_sum") or [0.0])[idx],
                "precipitation_probability_pct": (daily.get("precipitation_probability_max") or [None])[idx],
                "wind_max_kmh": (daily.get("wind_speed_10m_max") or [None])[idx],
            }
        )

    retrieved_at = datetime.now(timezone.utc).isoformat()
    current_data = {
        "temperature_c": current.get("temperature_2m"),
        "humidity_pct": current.get("relative_humidity_2m"),
        "rainfall_mm": current.get("rain", current.get("precipitation", 0.0)),
        "precipitation_mm": current.get("precipitation", 0.0),
        "wind_speed_kmh": current.get("wind_speed_10m"),
        "weather_code": weather_code,
        "condition": condition,
        "observed_time": current.get("time"),
    }

    advisories = build_farming_advisories(current_data, forecast_days)

    return {
        "location": resolved_name,
        "latitude": latitude,
        "longitude": longitude,
        "timezone": payload.get("timezone", "auto"),
        "retrieved_at": retrieved_at,
        "source": "Open-Meteo API",
        "current": current_data,
        "forecast": forecast_days,
        "advisories": advisories,
    }


def build_farming_advisories(current: dict[str, Any], forecast: list[dict[str, Any]]) -> dict[str, Any]:
    """Generate cautious deterministic agricultural guidance from real weather metrics."""
    temp = float(current.get("temperature_c") or 0.0)
    humidity = float(current.get("humidity_pct") or 0.0)
    rain_now = float(current.get("rainfall_mm") or 0.0)
    wind = float(current.get("wind_speed_kmh") or 0.0)

    next_2_days_rain = sum(float(d.get("precipitation_mm") or 0.0) for d in forecast[:2])
    max_prob_48h = max(
        [float(d.get("precipitation_probability_pct") or 0.0) for d in forecast[:2]] or [0.0]
    )

    # Spraying guidance (cautious!)
    if rain_now > 0.2 or max_prob_48h >= 60 or next_2_days_rain >= 5.0:
        spraying = (
            "Caution: Rain is active or likely soon. Avoid foliar spraying now because rain can wash off "
            "inputs and cause runoff. Wait for a dry window and follow label rainfastness guidance."
        )
        spraying_suitable = False
    elif wind > 15.0:
        spraying = (
            f"Caution: Wind speed is elevated ({wind:.1f} km/h). Avoid spraying to prevent chemical drift "
            "onto neighboring crops or water sources; wait until winds calm below ~10-12 km/h."
        )
        spraying_suitable = False
    elif temp > 34.0:
        spraying = (
            f"Caution: High temperature ({temp:.1f} °C) increases evaporation and leaf scorch risk. "
            "If spraying is necessary, prefer early morning or late afternoon when conditions are cooler and calm."
        )
        spraying_suitable = False
    else:
        spraying = (
            "Current wind and dry conditions appear relatively calm for careful spraying during early morning "
            "or late afternoon, provided local forecast stays dry and label conditions are followed."
        )
        spraying_suitable = True

    # Irrigation guidance
    if rain_now >= 2.0 or next_2_days_rain >= 10.0:
        irrigation = (
            f"Significant rainfall is occurring or forecast ({next_2_days_rain:.1f} mm over 48h). "
            "Delay routine irrigation and check field drainage channels to prevent waterlogging."
        )
    elif temp >= 33.0 and humidity < 45.0:
        irrigation = (
            "Warm and dry atmospheric demand detected. Check root-zone soil moisture and irrigate during "
            "early morning or evening to minimize evaporation losses."
        )
    else:
        irrigation = (
            "Check soil moisture at root depth (5–10 cm) before irrigating; schedule irrigation in early "
            "morning or evening based on crop growth stage."
        )

    # Weather alerts
    alerts: list[str] = []
    heavy_rain_days = [d["date"] for d in forecast[:5] if float(d.get("precipitation_mm") or 0.0) >= 35.0]
    if rain_now >= 15.0 or heavy_rain_days:
        alerts.append(
            f"Heavy rainfall risk detected (dates: {', '.join(heavy_rain_days) or 'today'}). "
            "Clear drainage bunds, postpone fertilizer top-dressing, and protect harvested produce."
        )
    if temp >= 38.0:
        alerts.append(
            f"Heat stress alert ({temp:.1f} °C). Apply light mulch and monitor young seedlings and livestock water."
        )
    if wind >= 30.0:
        alerts.append(
            f"Strong wind alert ({wind:.1f} km/h). Support staked crops (tomato, banana) and secure nursery shade nets."
        )
    if humidity >= 85.0 and 15.0 <= temp <= 28.0:
        alerts.append(
            "High humidity with moderate temperature can favor fungal/oomycete diseases (such as blights). "
            "Scout lower leaves closely."
        )

    return {
        "spraying_suitable": spraying_suitable,
        "spraying_guidance": spraying,
        "irrigation_guidance": irrigation,
        "alerts": alerts,
        "general_recommendations": [
            irrigation,
            spraying,
            *(alerts if alerts else ["No severe weather alerts detected in the current Open-Meteo window."]),
        ],
    }
