import asyncio
import html
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import List

import aiosmtplib

from app.config import settings

logger = logging.getLogger(__name__)
EMAIL_TIMEOUT_SECONDS = 15


async def send_email(
    to_email: List[str],
    subject: str,
    body: str,
    html: bool = True
):
    """Send email using SMTP with a bounded timeout."""
    message = MIMEMultipart("alternative")
    message["From"] = settings.SMTP_FROM or settings.SMTP_USER
    message["To"] = ", ".join(to_email)
    message["Subject"] = subject.replace("\r", "").replace("\n", " ")

    if html:
        message.attach(MIMEText(body, "html"))
    else:
        message.attach(MIMEText(body, "plain"))

    try:
        await asyncio.wait_for(
            aiosmtplib.send(
                message,
                hostname=settings.SMTP_HOST,
                port=settings.SMTP_PORT,
                username=settings.SMTP_USER,
                password=settings.SMTP_PASSWORD,
                start_tls=True,
            ),
            timeout=EMAIL_TIMEOUT_SECONDS,
        )
        return True
    except asyncio.TimeoutError:
        logger.warning("Email timed out")
        return False
    except Exception as exc:
        logger.warning("Email delivery failed: %s", type(exc).__name__)
        return False


async def send_contact_notification(name: str, email: str, subject: str, message: str):
    """Send notification email when contact form is submitted."""
    safe_name = html.escape(name, quote=True)
    safe_email = html.escape(email, quote=True)
    safe_subject = html.escape(subject, quote=True)
    safe_message = html.escape(message, quote=True)

    email_body = f"""
    <html>
    <body style="font-family: Arial; background:#f4f4f4; padding:20px;">
        <div style="max-width:600px;margin:auto;background:white;padding:20px;border-radius:8px;">
            <h2 style="color:#3b82f6;">New Contact Form Submission</h2>

            <p><b>Name:</b> {safe_name}</p>
            <p><b>Email:</b> {safe_email}</p>
            <p><b>Subject:</b> {safe_subject}</p>
            <p><b>Message:</b></p>

            <p>{safe_message}</p>

            <hr>

            <p style="font-size:12px;color:gray;">
            Sent from your Portfolio Website
            </p>
        </div>
    </body>
    </html>
    """

    return await send_email(
        to_email=[settings.ADMIN_EMAIL] if settings.ADMIN_EMAIL else [],
        subject=f"Portfolio Contact: {subject}",
        body=email_body,
        html=True
    )


async def send_welcome_email(to_email: str, name: str):
    """Send welcome email to new user."""
    safe_name = html.escape(name, quote=True)
    email_body = f"""
    <html>
    <body style="font-family: Arial; background:#f4f4f4; padding:20px;">
        <div style="max-width:600px;margin:auto;background:white;padding:20px;border-radius:8px;">

            <h1 style="color:#3b82f6;">Welcome {safe_name} 👋</h1>

            <p>
            Thank you for registering on our portfolio platform.
            Your account has been created successfully.
            </p>

            <p>
            You can now explore projects and connect with us.
            </p>

            <hr>

            <p style="font-size:12px;color:gray;">
            © 2026 Portfolio Backend API
            </p>

        </div>
    </body>
    </html>
    """

    if not to_email:
        return False
    return await send_email(
        to_email=[to_email],
        subject="Welcome to Portfolio Platform",
        body=email_body,
        html=True
    )
