import asyncio
import html
import logging
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import aiosmtplib
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field, field_validator

from app.config import settings
from app.database import get_collection
from app.utils.auth import get_current_admin_user
from app.utils.rate_limit import enforce_rate_limit

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/contact", tags=["Contact"])

EMAIL_TIMEOUT_SECONDS = 15


class ContactForm(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr = Field(..., max_length=254)
    subject: str = Field(..., min_length=3, max_length=200)
    message: str = Field(..., min_length=10, max_length=2000)
    website: str = Field(default="", max_length=500)

    @field_validator("name", "email", "subject", "message", "website", mode="before")
    @classmethod
    def strip_whitespace(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("name", "subject")
    @classmethod
    def single_line_text(cls, value: str) -> str:
        if any(ord(char) < 32 or ord(char) == 127 for char in value):
            raise ValueError("Control characters are not allowed")
        return value

    @field_validator("message")
    @classmethod
    def clean_message(cls, value: str) -> str:
        cleaned = "".join(
            char for char in value
            if char in "\n\t" or (ord(char) >= 32 and ord(char) != 127)
        )
        if len(cleaned.strip()) < 10:
            raise ValueError("Message is too short")
        return cleaned


def _smtp_config() -> tuple[str, int, str, str, str, str]:
    user = settings.SMTP_USER
    password = settings.SMTP_PASSWORD
    sender = settings.SMTP_FROM or user
    admin = settings.ADMIN_EMAIL or "Rabif1820@gmail.com"
    return settings.SMTP_HOST, settings.SMTP_PORT, user, password, sender, admin


async def _deliver(msg: MIMEMultipart) -> bool:
    """Send a prepared MIME message via SMTP with a hard timeout."""
    host, port, user, password, _sender, _admin = _smtp_config()
    try:
        await asyncio.wait_for(
            aiosmtplib.send(
                msg,
                hostname=host,
                port=port,
                username=user,
                password=password,
                start_tls=True,
            ),
            timeout=EMAIL_TIMEOUT_SECONDS,
        )
        return True
    except asyncio.TimeoutError:
        logger.warning("Contact email timed out")
        return False
    except Exception as exc:
        logger.warning("Contact email delivery failed: %s", type(exc).__name__)
        return False


async def send_email_notification(name: str, email: str, subject: str, message: str) -> bool:
    """Send email notification using SMTP (async, non-blocking)."""
    _host, _port, _user, password, sender, admin = _smtp_config()
    if not password or not sender:
        logger.info("SMTP is not configured; skipping contact notification")
        return False

    safe_name = html.escape(name, quote=True)
    safe_email = html.escape(email, quote=True)
    safe_subject = html.escape(subject, quote=True)
    safe_message = html.escape(message, quote=True)

    msg = MIMEMultipart()
    msg["From"] = sender
    msg["To"] = admin
    msg["Subject"] = "New contact form message"
    msg["Reply-To"] = email

    body = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background: #0070f3; color: white; padding: 20px; text-align: center; border-radius: 10px 10px 0 0; }}
            .content {{ padding: 20px; background: #f9f9f9; border-radius: 0 0 10px 10px; }}
            .field {{ margin: 15px 0; padding: 10px; background: white; border-radius: 8px; }}
            .label {{ font-weight: bold; color: #333; }}
            .value {{ margin-top: 5px; }}
            .footer {{ text-align: center; color: #666; font-size: 12px; margin-top: 20px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h2>New Contact Form Submission</h2>
            </div>
            <div class="content">
                <div class="field">
                    <div class="label">Name:</div>
                    <div class="value"><strong>{safe_name}</strong></div>
                </div>
                <div class="field">
                    <div class="label">Email:</div>
                    <div class="value">{safe_email}</div>
                </div>
                <div class="field">
                    <div class="label">Subject:</div>
                    <div class="value"><strong>{safe_subject}</strong></div>
                </div>
                <div class="field">
                    <div class="label">Message:</div>
                    <div class="value" style="padding: 10px; background: #f0f0f0; border-radius: 5px; white-space: pre-wrap;">{safe_message}</div>
                </div>
            </div>
            <div class="footer">
                <p>This message was sent from your portfolio website</p>
                <p style="font-size: 10px; color: #999;">Sent: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}</p>
            </div>
        </div>
    </body>
    </html>
    """
    msg.attach(MIMEText(body, "html"))
    sent = await _deliver(msg)
    if sent:
        logger.info("Contact notification sent")
    return sent


async def send_auto_reply(name: str, email: str) -> bool:
    """Send a short confirmation email back to the visitor."""
    _host, _port, _user, password, sender, _admin = _smtp_config()
    if not password or not sender:
        return False

    safe_name = html.escape(name, quote=True)
    msg = MIMEMultipart()
    msg["From"] = sender
    msg["To"] = email
    msg["Subject"] = "Got your message - Fazal-E-Rabbi Abbasi"
    msg.attach(MIMEText(f"""
    <html><body style="font-family: Arial, sans-serif; color: #333;">
        <p>Hi {safe_name},</p>
        <p>Thanks for reaching out through my portfolio. Your message has been received - I'll get back to you soon.</p>
        <p style="color:#888;font-size:12px;">- Fazal-E-Rabbi Abbasi<br>Full Stack Web Developer &amp; AI Engineer, Abbottabad, Pakistan</p>
    </body></html>
    """, "html"))
    return await _deliver(msg)


async def _handle_contact(request: Request, form: ContactForm):
    await enforce_rate_limit(request, scope="contact", limit=5, window_seconds=60)

    if form.website:
        return {"success": True, "message": "Message sent successfully!"}

    contacts = get_collection("contacts")
    if contacts is None:
        raise HTTPException(
            status_code=503,
            detail="The contact service is temporarily unavailable. Please use the email link or WhatsApp.",
        )

    contact = {
        "name": form.name,
        "email": str(form.email),
        "subject": form.subject,
        "message": form.message,
        "status": "unread",
        "created_at": datetime.now(timezone.utc),
    }

    try:
        result = await asyncio.wait_for(contacts.insert_one(contact), timeout=8.0)
    except asyncio.TimeoutError:
        logger.warning("Contact database write timed out")
        raise HTTPException(
            status_code=503,
            detail="The contact service is temporarily unavailable. Please use the email link or WhatsApp.",
        )
    except Exception as exc:
        logger.error("Contact database write failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=500,
            detail="Something went wrong while sending your message. Please try again or use the email link / WhatsApp.",
        )

    try:
        email_sent, _ = await asyncio.gather(
            send_email_notification(form.name, str(form.email), form.subject, form.message),
            send_auto_reply(form.name, str(form.email)),
        )
    except Exception as exc:
        logger.warning("Contact email dispatch failed: %s", type(exc).__name__)
        email_sent = False

    return {
        "success": True,
        "message": "Message sent successfully!" + (" Email notification sent." if email_sent else ""),
        "id": str(result.inserted_id),
        "email_sent": email_sent,
    }


@router.post("")
@router.post("/", include_in_schema=False)
async def send_contact(request: Request, form: ContactForm):
    return await _handle_contact(request, form)


@router.get("")
@router.get("/", include_in_schema=False)
async def get_contact_info(current_user: dict = Depends(get_current_admin_user)):
    """Get contact information - ADMIN ONLY"""
    return {
        "email": "Rabif1820@gmail.com",
        "phone": "+923110853195"
    }


@router.get("/all")
async def get_all_contacts(current_user: dict = Depends(get_current_admin_user)):
    """Get all contacts - ADMIN ONLY"""
    contacts_collection = get_collection("contacts")
    if contacts_collection is None:
        raise HTTPException(status_code=503, detail="Contacts are temporarily unavailable.")

    try:
        contacts = await asyncio.wait_for(
            contacts_collection.find({}).sort("created_at", -1).to_list(length=100),
            timeout=8.0,
        )
    except asyncio.TimeoutError:
        raise HTTPException(status_code=503, detail="Contacts are temporarily unavailable.")

    return [
        {
            "id": str(c["_id"]),
            "name": c["name"],
            "email": c["email"],
            "subject": c["subject"],
            "message": c["message"],
            "status": c.get("status", "unread"),
            "created_at": c.get("created_at")
        }
        for c in contacts
    ]
