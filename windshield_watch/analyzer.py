"""
analyzer.py — Determine whether a windshield cover is needed overnight.

Science behind the logic
------------------------
A car windshield is an excellent *radiator* — on clear, calm nights it can
lose heat so efficiently that its surface drops **10-15 °F below** the
ambient air temperature.  This is why frost appears on your windshield even
when the air temp is above freezing.

Three categories of "cover needed" conditions:

1. **Precipitation-based** (obvious):
   - Snow, snow grains, snow showers  (WMO codes 71-77, 85-86)
   - Freezing rain / freezing drizzle  (WMO codes 56-57, 66-67)
   - Depositing rime fog               (WMO code 48)

2. **Frost** (sneaky):
   Frost forms when the windshield surface temperature drops to or below
   32 °F *and* there is enough moisture in the air (dew point near the
   surface temperature).  We estimate the windshield surface temp using:
       surface_temp ≈ air_temp − (max_cooling × cloud_factor × wind_factor)
   where clear skies and calm winds maximize radiative cooling.

3. **General freeze with moisture**:
   Even moderate humidity + sub-freezing air temps can produce a thin glaze
   of ice on the glass.
"""

import pandas as pd
from dataclasses import dataclass, field


# ── WMO Weather-Code Groups ──────────────────────────────────────────
SNOW_CODES = {71, 73, 75, 77, 85, 86}
FREEZING_PRECIP_CODES = {56, 57, 66, 67}
RIME_FOG_CODES = {48}

#Descriptions for WMO codes
WMO_DESCRIPTIONS = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Freezing fog",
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
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm w/ slight hail",
    99: "Thunderstorm w/ heavy hail",
}


@dataclass
class AnalysisResult:
    """Holds the final recommendation and supporting details."""

    cover_needed: bool = False
    risk_level: str = "none"  # none | low | moderate | high
    reasons: list = field(default_factory=list)
    low_temp_f: float = None
    overnight_df: pd.DataFrame = None


# ── Helper: estimate windshield surface temperature ──────────────────
def _estimate_surface_temp(
    air_temp_f: float, cloud_cover_pct: float, wind_speed_mph: float
) -> float:
    """
    Estimate the windshield surface temperature using a simplified
    radiative-cooling model.

    - Max cooling offset: 12 °F (clear sky, no wind)
    - Cloud cover reduces cooling  (overcast → no cooling)
    - Wind reduces cooling          (>15 mph → no cooling)
    """
    MAX_COOLING = 12.0  # °F
    cloud_factor = 1.0 - (cloud_cover_pct / 100.0)
    wind_factor = max(0.0, 1.0 - (wind_speed_mph / 15.0))
    cooling = MAX_COOLING * cloud_factor * wind_factor
    return air_temp_f - cooling


# ── Main analysis function ───────────────────────────────────────────
def analyze_overnight(df: pd.DataFrame) -> AnalysisResult:
    """
    Analyze an overnight DataFrame and decide if the cover is needed.

    Parameters
    ----------
    df : DataFrame from weather.get_overnight_forecast()

    Returns
    -------
    AnalysisResult with recommendation, reasons, and annotated DataFrame.
    """
    result = AnalysisResult()
    risk_score = 0

    if df.empty:
        result.reasons.append("⚠️  No forecast data available for tonight.")
        return result

    result.low_temp_f = df["temp_f"].min()

    # ── Add helper columns to the DataFrame ──────────────────────────
    df["condition"] = df["weather_code"].map(WMO_DESCRIPTIONS).fillna("Unknown")
    df["est_surface_f"] = df.apply(
        lambda r: round(
            _estimate_surface_temp(r["temp_f"], r["cloud_cover_pct"], r["wind_speed_mph"]),
            1,
        ),
        axis=1,
    )

    # ── Check 1: Snow ────────────────────────────────────────────────
    snow_hours = df[df["weather_code"].isin(SNOW_CODES)]
    if not snow_hours.empty:
        risk_score += 3
        result.reasons.append(
            f"❄️  Snow expected during {len(snow_hours)} hour(s) overnight"
        )

    # ── Check 2: Freezing rain / drizzle ─────────────────────────────
    fz_hours = df[df["weather_code"].isin(FREEZING_PRECIP_CODES)]
    if not fz_hours.empty:
        risk_score += 3
        result.reasons.append(
            f"🧊 Freezing rain/drizzle expected during {len(fz_hours)} hour(s)"
        )

    # ── Check 3: Depositing rime fog ─────────────────────────────────
    rime_hours = df[df["weather_code"].isin(RIME_FOG_CODES)]
    if not rime_hours.empty:
        risk_score += 2
        result.reasons.append(
            f"🌫️  Freezing fog expected during {len(rime_hours)} hour(s)"
        )

    # ── Check 4: Frost risk (radiative cooling) ─────────────────────
    # Use the est_surface_f column we already computed above.
    # Frost forms when surface ≤ 32°F and dew point is close enough
    # that moisture can deposit/condense and freeze on the glass.
    frost_mask = (df["est_surface_f"] <= 32) & (df["dew_point_f"] >= (df["est_surface_f"] - 5))
    frost_hours = frost_mask.sum()

    if frost_hours > 0 and risk_score < 3:
        # Only add frost reason if not already flagged by snow/ice
        risk_score += 2
        result.reasons.append(
            f"🥶 Frost likely — windshield may drop below freezing "
            f"({frost_hours} hour(s), overnight low {result.low_temp_f:.0f}°F)"
        )

    # ── Determine final risk level & recommendation ──────────────────
    if risk_score >= 3:
        result.risk_level = "high"
    elif risk_score >= 2:
        result.risk_level = "moderate"
    elif risk_score >= 1:
        result.risk_level = "low"
    else:
        result.risk_level = "none"

    result.cover_needed = risk_score >= 2  # moderate or higher → use cover

    # If no cover needed but it's chilly, add an informational note
    if not result.cover_needed and result.low_temp_f is not None:
        if result.low_temp_f <= 38:
            result.reasons.append(
                f"⚠️  Low of {result.low_temp_f:.0f}°F but frost unlikely "
                f"(windy/cloudy conditions limit radiative cooling)"
            )

    if not result.reasons:
        result.reasons.append("✅ Conditions look clear and mild — no cover needed!")

    result.overnight_df = df
    return result
