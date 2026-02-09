"""
main.py — WindshieldWatch entry point.

Fetches tonight's forecast, analyzes conditions, and emails the result.
Designed to be run daily at 8 PM via GitHub Actions (or manually).
"""

import os
import sys
from dotenv import load_dotenv

from windshield_watch.weather import get_overnight_forecast
from windshield_watch.analyzer import analyze_overnight
from windshield_watch.notifier import send_email


def main():
    # Load .env for local development (GitHub Actions uses repo secrets)
    load_dotenv()

    # ── Read configuration from environment variables ────────────────
    latitude = float(os.environ.get("LATITUDE", 41.8775))
    longitude = float(os.environ.get("LONGITUDE", -88.0673))
    timezone = os.environ.get("TIMEZONE", "America/Chicago")

    email_address = os.environ.get("EMAIL_ADDRESS")
    email_password = os.environ.get("EMAIL_PASSWORD")
    recipient_email = os.environ.get("RECIPIENT_EMAIL", email_address)

    if not email_address or not email_password:
        print("❌ Missing EMAIL_ADDRESS or EMAIL_PASSWORD.")
        print("   Set them in a .env file or as GitHub Actions secrets.")
        sys.exit(1)

    # ── Step 1: Fetch overnight weather data ─────────────────────────
    print(f"📡 Fetching forecast for ({latitude}, {longitude})...")
    overnight_df = get_overnight_forecast(latitude, longitude, timezone)

    if overnight_df.empty:
        print("⚠️  No overnight data returned. Check your coordinates/timezone.")
        sys.exit(1)

    print(f"   Got {len(overnight_df)} hours of overnight data.")

    # ── Step 2: Analyze conditions ───────────────────────────────────
    result = analyze_overnight(overnight_df)

    print(f"\n{'='*50}")
    print(f"  COVER NEEDED: {'YES ❄️' if result.cover_needed else 'NO ✅'}")
    print(f"  Risk Level:   {result.risk_level.upper()}")
    print(f"  Overnight Low: {result.low_temp_f:.0f}°F")
    print(f"{'='*50}")
    for reason in result.reasons:
        print(f"  {reason}")
    print()

    # ── Step 3: Send email ───────────────────────────────────────────
    send_email(result, email_address, email_password, recipient_email)
    print("✅ Done!")


if __name__ == "__main__":
    main()
