"""Real-time Weather Intelligence service using Open-Meteo API with MET Norway fallback."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
import time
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

_GEOCODE_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_WEATHER_CACHE: dict[tuple[float, float], tuple[float, dict[str, Any]]] = {}
GEOCODE_CACHE_TTL_SEC = 3600
WEATHER_CACHE_TTL_SEC = 900  # 15 minutes


class WeatherServiceError(RuntimeError):
    """Raised when geocoding or weather APIs fail."""


def _geocode_nominatim(cleaned: str) -> Optional[dict[str, Any]]:
    """Fallback real geocoder using OpenStreetMap Nominatim when Open-Meteo is rate-limited."""
    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": cleaned, "format": "json", "limit": 5, "countrycodes": "in"},
            headers={"User-Agent": "KrishiAI-Agriculture-Assistant/1.0"},
            timeout=10,
        )
        if resp.status_code != 200:
            return None
        results = resp.json() or []
        if not results:
            resp2 = requests.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": cleaned, "format": "json", "limit": 3},
                headers={"User-Agent": "KrishiAI-Agriculture-Assistant/1.0"},
                timeout=10,
            )
            results = resp2.json() if resp2.status_code == 200 else []
        if not results:
            return None
        chosen = results[0]
        return {
            "name": cleaned,
            "display_name": chosen.get("display_name", cleaned),
            "latitude": float(chosen["lat"]),
            "longitude": float(chosen["lon"]),
            "timezone": "Asia/Kolkata",
        }
    except Exception:
        return None


def geocode_location(location_name: str) -> dict[str, Any]:
    """Resolve a village, city, or district name to coordinates."""
    cleaned = location_name.strip()
    if not cleaned:
        raise WeatherServiceError("Location name cannot be empty.")

    cache_key = cleaned.lower()
    now = time.time()
    cached = _GEOCODE_CACHE.get(cache_key)
    if cached and (now - cached[0]) < GEOCODE_CACHE_TTL_SEC:
        return cached[1]

    url = f"{Config.GEOCODING_API_BASE_URL}/search"
    try:
        resp = requests.get(
            url,
            params={"name": cleaned, "count": 5, "language": "en", "format": "json"},
            timeout=10,
        )
        if resp.status_code == 429:
            fallback = _geocode_nominatim(cleaned)
            if fallback:
                _GEOCODE_CACHE[cache_key] = (now, fallback)
                return fallback
            raise WeatherServiceError("Location lookup is temporarily rate-limited. Please try again shortly.")
        resp.raise_for_status()
        data = resp.json()
    except WeatherServiceError:
        raise
    except requests.RequestException as exc:
        fallback = _geocode_nominatim(cleaned)
        if fallback:
            _GEOCODE_CACHE[cache_key] = (now, fallback)
            return fallback
        raise WeatherServiceError(f"Location lookup failed: {exc}") from exc

    results = data.get("results") or []
    if not results:
        fallback = _geocode_nominatim(cleaned)
        if fallback:
            _GEOCODE_CACHE[cache_key] = (now, fallback)
            return fallback
        raise WeatherServiceError(
            f"Could not find coordinates for '{cleaned}'. Try entering the nearest town or district."
        )

    chosen = next((r for r in results if r.get("country_code") == "IN"), results[0])
    display_parts = [chosen.get("name"), chosen.get("admin1"), chosen.get("country")]
    display_name = ", ".join(p for p in display_parts if p)

    resolved = {
        "name": chosen.get("name", cleaned),
        "display_name": display_name,
        "latitude": float(chosen["latitude"]),
        "longitude": float(chosen["longitude"]),
        "timezone": chosen.get("timezone", "Asia/Kolkata"),
    }
    _GEOCODE_CACHE[cache_key] = (now, resolved)
    return resolved


def _fetch_met_norway_weather(latitude: float, longitude: float, resolved_name: str) -> dict[str, Any]:
    """Fetch real weather & 7-day forecast from MET Norway Locationforecast 2.0 when Open-Meteo is rate-limited."""
    resp = requests.get(
        "https://api.met.no/weatherapi/locationforecast/2.0/compact",
        params={"lat": round(latitude, 4), "lon": round(longitude, 4)},
        headers={"User-Agent": "KrishiAI-Agriculture-Assistant/1.0"},
        timeout=12,
    )
    resp.raise_for_status()
    payload = resp.json()
    timeseries = payload.get("properties", {}).get("timeseries") or []
    if not timeseries:
        raise WeatherServiceError("Weather fallback service returned an empty forecast.")

    first = timeseries[0]
    first_data = first.get("data", {})
    details = first_data.get("instant", {}).get("details", {})
    next_1h = first_data.get("next_1_hours", {})
    rain_1h = float(next_1h.get("details", {}).get("precipitation_amount") or 0.0)
    symbol = (next_1h.get("summary", {}).get("symbol_code") or "partlycloudy").replace("_", " ").title()
    wind_ms = float(details.get("wind_speed") or 0.0)

    current_data = {
        "temperature_c": round(float(details.get("air_temperature") or 0.0), 1),
        "humidity_pct": round(float(details.get("relative_humidity") or 0.0)),
        "rainfall_mm": round(rain_1h, 2),
        "precipitation_mm": round(rain_1h, 2),
        "wind_speed_kmh": round(wind_ms * 3.6, 1),
        "weather_code": 0,
        "condition": symbol,
        "observed_time": first.get("time"),
    }

    by_day: dict[str, dict[str, list[Any]]] = defaultdict(
        lambda: {"temps": [], "rain": [], "winds": [], "conds": []}
    )
    for entry in timeseries:
        ts = entry.get("time", "")
        day_str = ts[:10]
        if not day_str:
            continue
        ed = entry.get("data", {})
        inst = ed.get("instant", {}).get("details", {})
        if inst.get("air_temperature") is not None:
            by_day[day_str]["temps"].append(float(inst["air_temperature"]))
        if inst.get("wind_speed") is not None:
            by_day[day_str]["winds"].append(float(inst["wind_speed"]) * 3.6)
        precip = None
        cond = None
        for horizon in ("next_1_hours", "next_6_hours", "next_12_hours"):
            block = ed.get(horizon)
            if block:
                if precip is None and block.get("details", {}).get("precipitation_amount") is not None:
                    precip = float(block["details"]["precipitation_amount"])
                if cond is None and block.get("summary", {}).get("symbol_code"):
                    cond = block["summary"]["symbol_code"].replace("_", " ").title()
        if precip is not None:
            by_day[day_str]["rain"].append(precip)
        if cond:
            by_day[day_str]["conds"].append(cond)

    forecast_days = []
    for day_str in sorted(by_day.keys())[:7]:
        bucket = by_day[day_str]
        rain_sum = round(sum(bucket["rain"]), 1)
        forecast_days.append(
            {
                "date": day_str,
                "condition": bucket["conds"][0] if bucket["conds"] else symbol,
                "temp_max_c": round(max(bucket["temps"]), 1) if bucket["temps"] else current_data["temperature_c"],
                "temp_min_c": round(min(bucket["temps"]), 1) if bucket["temps"] else current_data["temperature_c"],
                "precipitation_mm": rain_sum,
                "precipitation_probability_pct": 70 if rain_sum >= 2.0 else (30 if rain_sum > 0 else 5),
                "wind_max_kmh": round(max(bucket["winds"]), 1) if bucket["winds"] else current_data["wind_speed_kmh"],
            }
        )

    return {
        "location": resolved_name,
        "latitude": latitude,
        "longitude": longitude,
        "timezone": "auto",
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "source": "MET Norway Weather API",
        "current": current_data,
        "forecast": forecast_days,
        "advisories": build_farming_advisories(current_data, forecast_days),
    }


def fetch_real_weather(
    location: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
) -> dict[str, Any]:
    """Fetch real current conditions and 7-day forecast from Open-Meteo (with MET Norway fallback)."""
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

    cache_key = (round(float(latitude), 2), round(float(longitude), 2))
    now = time.time()
    cached = _WEATHER_CACHE.get(cache_key)
    if cached and (now - cached[0]) < WEATHER_CACHE_TTL_SEC:
        copy = dict(cached[1])
        copy["location"] = resolved_name
        return copy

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
        if resp.status_code == 429:
            data = _fetch_met_norway_weather(latitude, longitude, resolved_name)
            _WEATHER_CACHE[cache_key] = (now, data)
            return data
        resp.raise_for_status()
        payload = resp.json()
    except requests.RequestException as exc:
        try:
            data = _fetch_met_norway_weather(latitude, longitude, resolved_name)
            _WEATHER_CACHE[cache_key] = (now, data)
            return data
        except Exception:
            raise WeatherServiceError(f"Weather API temporarily unavailable: {exc}") from exc

    current = payload.get("current") or {}
    daily = payload.get("daily") or {}
    if not current:
        raise WeatherServiceError("Weather service returned an empty current weather payload.")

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

    result = {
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
    _WEATHER_CACHE[cache_key] = (now, result)
    return result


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
            *(alerts if alerts else ["No severe weather alerts detected in the current weather window."]),
        ],
    }
