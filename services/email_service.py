"""Applicant decision email delivery. SMTP is optional and configured by environment."""
import os
import smtplib
from email.message import EmailMessage


def send_access_decision_email(to_email, full_name, status, decision_note=None, temp_password=None):
    """Return (success, message); never raise for a delivery failure."""
    host = os.getenv("SMTP_HOST", "").strip()
    port = int(os.getenv("SMTP_PORT", "587"))
    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")
    sender = os.getenv("SMTP_FROM_EMAIL", username).strip()
    use_tls = os.getenv("SMTP_USE_TLS", "true").strip().lower() in ("1", "true", "yes")

    if not all((host, username, password, sender)):
        return False, "Email is not configured. Set SMTP_HOST, SMTP_USERNAME, SMTP_PASSWORD and SMTP_FROM_EMAIL."

    approved = status == "APPROVED"
    subject = "Your EcoRoute access request was approved" if approved else "Update on your EcoRoute access request"
    if approved and temp_password:
        login_url = os.getenv("APP_URL", "").strip()
        body = (
            f"Hello {full_name},\n\nYour request to access EcoRoute has been approved "
            "and your account is ready.\n\n"
            f"Email (username): {to_email}\n"
            f"Temporary password: {temp_password}\n"
        )
        if login_url:
            body += f"Sign in at: {login_url}\n"
        body += (
            "\nFor your security you will be asked to choose a new password the first "
            "time you sign in. Please do not share this email or reply with passwords."
        )
        if decision_note:
            body += f"\n\nNote from the administrator: {decision_note}"
        body += "\n\nEcoRoute Administrator"
    elif approved:
        body = (
            f"Hello {full_name},\n\nYour request to access EcoRoute has been approved. "
            "The EcoRoute administrator will arrange your account setup separately.\n\n"
            "Please do not reply with passwords or other sensitive information.\n\nEcoRoute Administrator"
        )
    else:
        body = (
            f"Hello {full_name},\n\nThank you for your interest in EcoRoute. "
            "Unfortunately, your access request has not been approved at this time.\n"
        )
        if decision_note:
            body += f"\nNote from the administrator: {decision_note}\n"
        body += "\nThank you,\nEcoRoute Administrator"

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to_email
    msg.set_content(body)
    try:
        with smtplib.SMTP(host, port, timeout=15) as server:
            if use_tls:
                server.starttls()
            server.login(username, password)
            server.send_message(msg)
        return True, "Decision email sent successfully."
    except Exception as exc:
        # Avoid leaking SMTP credentials; return a concise diagnostic for the UI/log.
        return False, f"Decision saved, but email delivery failed ({type(exc).__name__}). Check SMTP settings."
