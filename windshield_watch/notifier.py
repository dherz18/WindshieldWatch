"""
notifier.py — Format and send the windshield-cover email via Gmail SMTP.
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from windshield_watch.analyzer import AnalysisResult


def _build_html(result: AnalysisResult) -> str:
    """Build a clean HTML email body from the analysis result."""

    if result.cover_needed:
        banner_color = "#c0392b"
        banner_text = "🧊 PUT THE COVER ON TONIGHT"
        banner_sub = f"Risk Level: {result.risk_level.upper()}"
    else:
        banner_color = "#27ae60"
        banner_text = "✅ NO COVER NEEDED TONIGHT"
        banner_sub = "Conditions look good!"

    # Build the reasons list
    reasons_html = "".join(f"<li>{r}</li>" for r in result.reasons)

    # Build the overnight forecast table
    table_rows = ""
    if result.overnight_df is not None and not result.overnight_df.empty:
        df = result.overnight_df
        for _, row in df.iterrows():
            time_str = row["time"].strftime("%-I %p")
            table_rows += f"""
            <tr>
                <td style="padding:6px 10px;border-bottom:1px solid #eee;">{time_str}</td>
                <td style="padding:6px 10px;border-bottom:1px solid #eee;">{row['temp_f']:.0f}°F</td>
                <td style="padding:6px 10px;border-bottom:1px solid #eee;">{row['est_surface_f']:.0f}°F</td>
                <td style="padding:6px 10px;border-bottom:1px solid #eee;">{row['condition']}</td>
                <td style="padding:6px 10px;border-bottom:1px solid #eee;">{row['wind_speed_mph']:.0f} mph</td>
                <td style="padding:6px 10px;border-bottom:1px solid #eee;">{row['cloud_cover_pct']:.0f}%</td>
                <td style="padding:6px 10px;border-bottom:1px solid #eee;">{row['precip_prob_pct']:.0f}%</td>
            </tr>"""

    low_temp_text = ""
    if result.low_temp_f is not None:
        low_temp_text = f"Overnight Low: <strong>{result.low_temp_f:.0f}°F</strong>"

    html = f"""
    <html>
    <head><meta charset="utf-8"></head>
    <body style="font-family: -apple-system, Arial, sans-serif; max-width: 700px; margin: auto; color: #333;">

        <!-- Banner -->
        <div style="background: {banner_color}; color: white; padding: 20px; text-align: center;
                    border-radius: 8px 8px 0 0;">
            <h1 style="margin: 0; font-size: 22px;">{banner_text}</h1>
            <p style="margin: 4px 0 0; opacity: 0.9;">{banner_sub}</p>
        </div>

        <!-- Body -->
        <div style="padding: 20px; background: #fafafa; border: 1px solid #e0e0e0;
                    border-top: none; border-radius: 0 0 8px 8px;">

            <!-- Key info -->
            <p style="font-size: 16px;">{low_temp_text}</p>

            <!-- Reasons -->
            <h3 style="margin-top: 20px;">Tonight's Factors</h3>
            <ul style="font-size: 15px; line-height: 1.8;">{reasons_html}</ul>

            <!-- Hourly Table -->
            <h3 style="margin-top: 25px;">Overnight Forecast (8 PM → 7 AM)</h3>
            <table style="width:100%; border-collapse:collapse; font-size:13px;">
                <thead>
                    <tr style="background:#e8e8e8;">
                        <th style="padding:8px 10px;text-align:left;">Time</th>
                        <th style="padding:8px 10px;text-align:left;">Air Temp</th>
                        <th style="padding:8px 10px;text-align:left;">Glass Est.</th>
                        <th style="padding:8px 10px;text-align:left;">Condition</th>
                        <th style="padding:8px 10px;text-align:left;">Wind</th>
                        <th style="padding:8px 10px;text-align:left;">Clouds</th>
                        <th style="padding:8px 10px;text-align:left;">Precip %</th>
                    </tr>
                </thead>
                <tbody>{table_rows}</tbody>
            </table>

            <!-- Footer -->
            <p style="margin-top: 25px; font-size: 12px; color: #888;">
                Powered by <a href="https://open-meteo.com/">Open-Meteo</a> &bull;
                WindshieldWatch &bull; Automated via GitHub Actions
            </p>
        </div>
    </body>
    </html>
    """
    return html


def send_email(
    result: AnalysisResult,
    sender_email: str,
    sender_password: str,
    recipient_email: str,
) -> None:
    """
    Send the windshield-cover recommendation email via Gmail SMTP.

    Parameters
    ----------
    result          : AnalysisResult from the analyzer
    sender_email    : Gmail address to send from
    sender_password : Gmail App Password (NOT your regular password)
    recipient_email : Email address to send the notification to
    """
    # Subject line
    if result.cover_needed:
        subject = "🧊 WindshieldWatch: Cover UP Tonight"
        if any("Snow" in r for r in result.reasons):
            subject += " — Snow Expected"
        elif any("Freezing" in r for r in result.reasons):
            subject += " — Freezing Precip Expected"
        else:
            subject += " — Frost Expected"
    else:
        subject = "✅ WindshieldWatch: No Cover Needed Tonight"

    # Build the message
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = recipient_email

    # Plain text fallback
    plain = f"{'COVER NEEDED' if result.cover_needed else 'NO COVER NEEDED'}\n\n"
    plain += "\n".join(result.reasons)
    msg.attach(MIMEText(plain, "plain"))

    # HTML version
    html = _build_html(result)
    msg.attach(MIMEText(html, "html"))

    # Send via Gmail SMTP
    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, recipient_email, msg.as_string())

    print(f"📧 Email sent to {recipient_email}")
