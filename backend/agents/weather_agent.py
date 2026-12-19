"""Agent 2: Real-Time Weather Intelligence & Farming Advisory Agent."""

from __future__ import annotations

from typing import Any, Optional

from backend.services.gemini_service import generate_grounded_farmer_response
from backend.services.weather_service import WeatherServiceError, fetch_real_weather


def run_weather_agent(
    location: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    language: str = "en",
    include_explanation: bool = True,
) -> dict[str, Any]:
    """Fetch real Open-Meteo weather data and generate cautious farming guidance."""
    try:
        weather_data = fetch_real_weather(
            location=location,
            latitude=latitude,
            longitude=longitude,
        )
    except WeatherServiceError as exc:
        return {
            "error": str(exc),
            "source": "Live Weather Service",
            "weather_available": False,
        }

    weather_data["weather_available"] = True
    if include_explanation:
        explanation = generate_grounded_farmer_response(
            user_message=(
                f"Summarize current weather, rain risk, irrigation advice, and spraying caution for "
                f"{weather_data['location']} in simple practical steps."
            ),
            language=language,
            agent_outputs={"weather": weather_data},
            retrieved_docs=[],
        )
        weather_data["explanation"] = explanation["text"]
        weather_data["ai_generated"] = explanation["ai_generated"]
    return weather_data
