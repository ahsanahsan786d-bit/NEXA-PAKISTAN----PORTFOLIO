"""
Outbound email via plain smtplib (no third-party mail SDK required).

Design choice: a contact-form submission must NEVER fail because email
sending failed. send_notification() always swallows its own errors and
logs them — the message is already safely stored in the database by the
time this runs.
"""
import smtplib
import logging
from email.message import EmailMessage
from flask import current_app

logger = logging.getLogger("portfolio.mailer")


def send_contact_notification(name: str, email: str, message: str) -> bool:
    """
    Best-effort email to the site owner when someone submits the contact form.
    Returns True if a send was attempted and succeeded, False otherwise.
    Never raises — callers should not need to handle exceptions from this.
    """
    cfg = current_app.config
    if not cfg.get("SMTP_HOST"):
        logger.info("SMTP not configured — skipping contact notification email.")
        return False

    try:
        msg = EmailMessage()
        msg["Subject"] = f"New portfolio contact message from {name}"
        msg["From"] = cfg["MAIL_FROM"]
        msg["To"] = cfg["NOTIFY_EMAIL"]
        msg["Reply-To"] = email
        msg.set_content(
            f"New message from your portfolio contact form.\n\n"
            f"Name:  {name}\n"
            f"Email: {email}\n\n"
            f"Message:\n{message}\n"
        )

        with smtplib.SMTP(cfg["SMTP_HOST"], cfg["SMTP_PORT"], timeout=10) as server:
            if cfg.get("SMTP_USE_TLS", True):
                server.starttls()
            if cfg.get("SMTP_USER") and cfg.get("SMTP_PASSWORD"):
                server.login(cfg["SMTP_USER"], cfg["SMTP_PASSWORD"])
            server.send_message(msg)

        logger.info("Contact notification email sent to %s", cfg["NOTIFY_EMAIL"])
        return True
    except Exception:
        # Intentionally broad: any SMTP/network failure must not bubble up
        # and break the contact form for the visitor.
        logger.exception("Failed to send contact notification email")
        return False
