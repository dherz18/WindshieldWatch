"""
weather.py — Fetch overnight weather forecast from the Open-Meteo API.

Uses the free Open-Meteo API (no API key required) to pull hourly
forecast data and return it as a clean pandas DataFrame.
"""

import requests
import pandas as pd
from zoneinfo import ZoneInfo


# Open-Meteo API endpoint (free, no key needed)
API_URL = "https://api.open-meteo.com/v1/forecast"

# Hourly fields we need for the analysis
HOURLY_FIELDS = [
    "temperature_2m",
    "dew_point_2m",
    "relative_humidity_2m",
    "weather_code",
    "cloud_cover",
    "wind_speed_10m",
    "precipitation_probability",
    "precipitation",
]


def fetch_forecast(latitude: float, longitude: float, timezone: str) -> pd.DataFrame:
    """
    Fetch a 2-day hourly forecast and return the full DataFrame.

    Parameters
    ----------
    latitude  : Location latitude  (e.g. 41.8775 for Glen Ellyn, IL)
    longitude : Location longitude (e.g. -88.0673)
    timezone  : IANA timezone string (e.g. "America/Chicago")

    Returns
    -------
    pd.DataFrame with columns:
        time, temp_f, dew_point_f, humidity_pct, weather_code,
        cloud_cover_pct, wind_speed_mph, precip_prob_pct, precip_in
    """
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": ",".join(HOURLY_FIELDS),
        "temperature_unit": "fahrenheit",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": timezone,
        "forecast_days": 2,
    }

    response = requests.get(API_URL, params=params, timeout=30)
    response.raise_for_status()
    hourly = response.json()["hourly"]

    df = pd.DataFrame(
        {
            "time": pd.to_datetime(hourly["time"]),
            "temp_f": hourly["temperature_2m"],
            "dew_point_f": hourly["dew_point_2m"],
            "humidity_pct": hourly["relative_humidity_2m"],
            "weather_code": hourly["weather_code"],
            "cloud_cover_pct": hourly["cloud_cover"],
            "wind_speed_mph": hourly["wind_speed_10m"],
            "precip_prob_pct": hourly["precipitation_probability"],
            "precip_in": hourly["precipitation"],
        }
    )
    return df


def get_overnight_forecast(
    latitude: float, longitude: float, timezone: str
) -> pd.DataFrame:
    """
    Return only the overnight window (8 PM tonight → 7 AM tomorrow).

    Uses the requested timezone to build the window so this works
    correctly on both your local machine AND a GitHub Actions runner
    (which defaults to UTC).
    """
    df = fetch_forecast(latitude, longitude, timezone)

    # Build the overnight window in the *requested* timezone so it
    # matches the naive local timestamps Open-Meteo returns.
    now_local = pd.Timestamp.now(tz=ZoneInfo(timezone))
    today_local = now_local.normalize()  # midnight today, local

    start = (today_local + pd.Timedelta(hours=20)).tz_localize(None)   # 8 PM
    end = (today_local + pd.Timedelta(days=1, hours=7)).tz_localize(None)  # 7 AM

    overnight = df[(df["time"] >= start) & (df["time"] <= end)].copy()
    overnight.reset_index(drop=True, inplace=True)
    return overnight
