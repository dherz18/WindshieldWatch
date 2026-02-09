# 🧊 WindshieldWatch

**Get a nightly email telling you whether to put your windshield cover on — so you never scrape ice again.**

WindshieldWatch checks the overnight forecast (8 PM → 7 AM) for your location and sends a simple email: **cover on** or **no cover needed**.

---

## How It Works

| Step           | What Happens                                                                                                    |
| -------------- | --------------------------------------------------------------------------------------------------------------- |
| **1. Fetch**   | Pulls hourly overnight weather data from the free [Open-Meteo API](https://open-meteo.com/) (no API key needed) |
| **2. Analyze** | Checks for snow, freezing rain, frost risk, and freezing fog using real meteorology (see below)                 |
| **3. Email**   | Sends a clean HTML email with the recommendation + an hourly breakdown                                          |

The whole thing runs automatically every night at 8 PM via **GitHub Actions** — completely free.

---

## What Conditions Trigger "Cover Needed"?

| Condition                      | How It's Detected                                                                                            |
| ------------------------------ | ------------------------------------------------------------------------------------------------------------ |
| ❄️ **Snow**                    | WMO weather codes for snow fall, snow grains, snow showers                                                   |
| 🧊 **Freezing Rain / Drizzle** | WMO codes for freezing precipitation                                                                         |
| 🌫️ **Freezing Fog**            | WMO code for depositing rime fog                                                                             |
| 🥶 **Frost**                   | Estimated windshield surface temp ≤ 32°F _and_ dew point is close enough for moisture to freeze on the glass |

### The Frost Model

Your windshield radiates heat to the sky much faster than the surrounding air. On a clear, calm night the glass surface can be **10–12 °F colder** than the air temperature. The analyzer estimates the windshield surface temperature based on:

- **Cloud cover** — clear skies = maximum radiative cooling
- **Wind speed** — calm winds = maximum cooling (no mixing)
- **Dew point** — if the glass drops below 32 °F and there's enough moisture, frost forms

This is why you sometimes get frost even when the weather app says 38 °F.

---

## Sample Emails

You can preview what the emails look like by opening the examples in `examples/`:

- `examples/cover_on.html` — what you'll get on a snowy night
- `examples/cover_off.html` — what you'll get when conditions are mild

Just open them in any browser.

---

## Quick Start

### 1. Clone the repo

```bash
git clone https://github.com/<your-username>/WindshieldWatch.git
cd WindshieldWatch
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Create your `.env` file

```bash
cp .env.example .env
```

Edit `.env` with your info:

```env
LATITUDE=41.8775            # Your latitude (https://www.latlong.net/)
LONGITUDE=-88.0673          # Your longitude
TIMEZONE=America/Chicago    # Your IANA timezone

EMAIL_ADDRESS=you@gmail.com
EMAIL_PASSWORD=xxxx xxxx xxxx xxxx   # Gmail App Password (see below)
RECIPIENT_EMAIL=you@gmail.com
```

### 4. Run it locally

```bash
python main.py
```

You should see output like:

```
📡 Fetching forecast for (41.8775, -88.0673)...
   Got 12 hours of overnight data.

==================================================
  COVER NEEDED: YES ❄️
  Risk Level:   HIGH
  Overnight Low: 18°F
==================================================
  ❄️  Snow expected during 4 hour(s) overnight
  🥶 Frost likely — windshield may drop below freezing (8 hour(s), overnight low 18°F)

📧 Email sent to you@gmail.com
✅ Done!
```

---

## Gmail App Password Setup

Gmail requires an **App Password** (not your regular password) to send emails programmatically.

1. Go to your [Google Account](https://myaccount.google.com/)
2. Navigate to **Security** → **2-Step Verification** (enable it if you haven't)
3. Go to [App Passwords](https://myaccount.google.com/apppasswords)
4. Select **Mail** and your device, then click **Generate**
5. Copy the 16-character password into your `.env` file as `EMAIL_PASSWORD`

---

## Automate with GitHub Actions

This is where the magic happens — GitHub will run the script every night for free.

### 1. Fork the repo

- Click **Fork** on GitHub (top right of this page)
- Then clone your fork:

```bash
git clone https://github.com/<your-username>/WindshieldWatch.git
cd WindshieldWatch
```

### 2. Add your secrets

Go to your repo on GitHub → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**

Add these **6 secrets**:

| Secret Name       | Value                                       |
| ----------------- | ------------------------------------------- |
| `LATITUDE`        | Your latitude (e.g. `41.8775`)              |
| `LONGITUDE`       | Your longitude (e.g. `-88.0673`)            |
| `TIMEZONE`        | Your IANA timezone (e.g. `America/Chicago`) |
| `EMAIL_ADDRESS`   | Your Gmail address                          |
| `EMAIL_PASSWORD`  | Your Gmail App Password                     |
| `RECIPIENT_EMAIL` | Where to send the email (can be the same)   |

### 3. Test it

Go to **Actions** → **Daily Windshield Check** → **Run workflow** → **Run workflow**

Check your email — you should get a notification within a minute or two.

### 4. That's it!

The workflow runs automatically every night at **8 PM CST** (2:00 AM UTC). During daylight saving time it shifts to 9 PM CDT, which is still fine.

> **Note:** GitHub Actions cron jobs can sometimes be delayed by a few minutes — this is normal and doesn't affect the forecast accuracy.

---

## Project Structure

```
WindshieldWatch/
├── main.py                          # Entry point — orchestrates everything
├── windshield_watch/
│   ├── __init__.py
│   ├── weather.py                   # Fetches forecast data → pandas DataFrame
│   ├── analyzer.py                  # Analyzes conditions → recommendation
│   └── notifier.py                  # Formats & sends the email
├── examples/
│   ├── cover_on.html                # Sample "cover needed" email
│   └── cover_off.html               # Sample "no cover needed" email
├── .github/workflows/
│   └── daily_check.yml              # GitHub Actions automation
├── .env.example                     # Template for environment variables
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Customization

**Different location?** Just update `LATITUDE`, `LONGITUDE`, and `TIMEZONE` in your `.env` or GitHub secrets.

**Different schedule?** Edit the cron expression in `.github/workflows/daily_check.yml`. Use [crontab.guru](https://crontab.guru/) to build your schedule (remember: GitHub Actions uses UTC).

**Adjust frost sensitivity?** In `windshield_watch/analyzer.py`, you can tweak `MAX_COOLING` (default 12°F) — increase it if you find you're still getting frost when the app says you won't.

---

## Tech Stack

- **Python 3.11+**
- **pandas** — for clean data handling
- **requests** — for the API call
- **Open-Meteo API** — free weather data, no key required
- **GitHub Actions** — free nightly automation

---

## License

MIT — use it, fork it, share it. Stay frost-free! 🚗
