"""Weather tool: Open-Meteo (free, no API key). Honest fallback if offline."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Weather:
    max_temp_c: float
    rain_mm: float
    rain_chance_pct: int | None
    source: str = "Open-Meteo"
    available: bool = True


def get_weather(lat: float, lon: float) -> Weather:
    try:
        import requests

        resp = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat, "longitude": lon,
                "daily": "temperature_2m_max,precipitation_sum,precipitation_probability_max",
                "forecast_days": 2, "timezone": "Asia/Kolkata",
            },
            timeout=6,
        )
        resp.raise_for_status()
        daily = resp.json()["daily"]
        # index 1 = tomorrow, the day the farmer would travel/sell
        i = 1 if len(daily["time"]) > 1 else 0
        return Weather(
            max_temp_c=float(daily["temperature_2m_max"][i]),
            rain_mm=float(daily["precipitation_sum"][i] or 0),
            rain_chance_pct=(int(daily["precipitation_probability_max"][i])
                             if daily.get("precipitation_probability_max")
                             and daily["precipitation_probability_max"][i] is not None else None),
        )
    except Exception:
        return Weather(max_temp_c=0, rain_mm=0, rain_chance_pct=None,
                       source="unavailable", available=False)
