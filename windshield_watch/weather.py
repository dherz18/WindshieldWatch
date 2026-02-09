"""
weather.py — Fetch overnight weather forecast from the Open-Meteo API.

Uses the free Open-Meteo API (no API key required) to pull hourly
forecast data and return it as a clean pandas DataFrame.
"""

import requests
import pandas as pd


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

    The times returned by Open-Meteo are already in the requested local
    timezone, so we compare naive timestamps directly.
    """
    df = fetch_forecast(latitude, longitude, timezone)

    # Build the overnight window: today at 8 PM → tomorrow at 7 AM
    today = pd.Timestamp.now().normalize()  # midnight today (naive)
    start = today + pd.Timedelta(hours=20)  # 8 PM
    end = today + pd.Timedelta(days=1, hours=7)  # 7 AM next day

    overnight = df[(df["time"] >= start) & (df["time"] <= end)].copy()
    overnight.reset_index(drop=True, inplace=True)
    return overnight
