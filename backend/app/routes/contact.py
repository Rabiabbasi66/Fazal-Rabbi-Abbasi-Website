from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, EmailStr, Field, field_validator
from datetime import datetime
import asyncio

import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from app.config import settings
from app.database import get_collection
from app.utils.auth import get_current_admin_user
from app.utils.rate_limit import limiter

router = APIRouter(prefix="/contact", tags=["Contact"])

class ContactForm(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr = Field(..., max_length=254)
    subject: str = Field(..., min_length=3, max_length=200)
    message: str = Field(..., min_length=10, max_length=2000)
    website: str = Field(default="", max_length=500)  # honeypot — bots fill this, humans never see it

    @field_validator("name", "email", "subject", "message", "website", mode="before")
    @classmethod
    def strip_whitespace(cls, value):
        return value.strip() if isinstance(value, str) else value

# ✅ Email configuration from settings (.env / Vercel env vars)
SMTP_HOST = settings.SMTP_HOST
SMTP_PORT = settings.SMTP_PORT
SMTP_USER = settings.SMTP_USER
SMTP_PASSWORD = settings.SMTP_PASSWORD
SMTP_FROM = settings.SMTP_FROM or settings.SMTP_USER
ADMIN_EMAIL = settings.ADMIN_EMAIL or "Rabif1820@gmail.com"

# SMTP must never hang the request on serverless (Vercel kills at ~10-60s)
EMAIL_TIMEOUT_SECONDS = 15

async def send_email_notification(name: str, email: str, subject: str, message: str):
    """Send email notification using SMTP (async, non-blocking)"""
    if not SMTP_PASSWORD:
        print("⚠️ SMTP_PASSWORD not set. Email not sent.")
        return False

    try:

        # Create email
        msg = MIMEMultipart()
        msg['From'] = SMTP_FROM
        msg['To'] = ADMIN_EMAIL
        if not msg['From']:
            print("⚠️ SMTP_FROM/SMTP_USER not set. Email not sent.")
            return False
        msg['Subject'] = f"📧 New Contact from {name}: {subject}"
        msg['Reply-To'] = email

        # Email body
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
                    <h2>📨 New Contact Form Submission</h2>
                </div>
                <div class="content">
                    <div class="field">
                        <div class="label">👤 Name:</div>
                        <div class="value"><strong>{name}</strong></div>
                    </div>
                    <div class="field">
                        <div class="label">📧 Email:</div>
                        <div class="value"><a href="mailto:{email}">{email}</a></div>
                    </div>
                    <div class="field">
                        <div class="label">📝 Subject:</div>
                        <div class="value"><strong>{subject}</strong></div>
                    </div>
                    <div class="field">
                        <div class="label">💬 Message:</div>
                        <div class="value" style="padding: 10px; background: #f0f0f0; border-radius: 5px;">{message}</div>
                    </div>
                </div>
                <div class="footer">
                    <p>This message was sent from your portfolio website</p>
                    <p style="font-size: 10px; color: #999;">Sent: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                </div>
            </div>
        </body>
        </html>
        """

        msg.attach(MIMEText(body, 'html'))

        # Send email (async SMTP with a hard timeout)
        sent = await _deliver(msg)
        if sent:
            print(f"✅ Email sent to {ADMIN_EMAIL}")
        return sent

    except Exception as e:
        print(f"❌ Email error: {e}")
        return False


async def _deliver(msg) -> bool:
    """Send a prepared MIME message via SMTP with a hard timeout."""
    try:
        await asyncio.wait_for(
            aiosmtplib.send(
                msg,
                hostname=SMTP_HOST,
                port=SMTP_PORT,
                username=SMTP_USER,
                password=SMTP_PASSWORD,
                start_tls=True,
            ),
            timeout=EMAIL_TIMEOUT_SECONDS,
        )
        return True
    except asyncio.TimeoutError:
        print(f"❌ Email timed out after {EMAIL_TIMEOUT_SECONDS}s (SMTP unreachable?)")
        return False
    except Exception as e:
        print(f"❌ Email error: {e}")
        return False


async def send_auto_reply(name: str, email: str):
    """Send a short confirmation email back to the visitor."""
    if not SMTP_PASSWORD or not SMTP_FROM:
        return False
    try:
        from html import escape
        msg = MIMEMultipart()
        msg['From'] = SMTP_FROM
        msg['To'] = email
        msg['Subject'] = "Got your message — Fazal-E-Rabbi Abbasi"
        msg.attach(MIMEText(f"""
        <html><body style="font-family: Arial, sans-serif; color: #333;">
            <p>Hi {escape(name)},</p>
            <p>Thanks for reaching out through my portfolio. Your message has been received — I'll get back to you soon.</p>
            <p style="color:#888;font-size:12px;">— Fazal-E-Rabbi Abbasi<br>Full Stack Web Developer &amp; AI Engineer, Abbottabad, Pakistan</p>
        </body></html>
        """, 'html'))
        return await _deliver(msg)
    except Exception as e:
        print(f"❌ Auto-reply error: {e}")
        return False


# ✅ POST is PUBLIC - anyone can send a message
@router.post("/")
@limiter.limit("5/minute")
async def send_contact(request: Request, form: ContactForm):
    # Honeypot: pretend success so bots don't retry, but store nothing.
    if form.website:
        return {"success": True, "message": "Message sent successfully!"}

    try:
        contacts = get_collection("contacts")

        contact = {
            "name": form.name,
            "email": form.email,
            "subject": form.subject,
            "message": form.message,
            "status": "unread",
            "created_at": datetime.utcnow()
        }

        result = await contacts.insert_one(contact)
        print(f"✅ Saved to MongoDB: {result.inserted_id}")

        # ✅ Send admin notification + visitor auto-reply concurrently.
        # Failures don't fail the request — the message is already in MongoDB.
        email_sent, _ = await asyncio.gather(
            send_email_notification(form.name, form.email, form.subject, form.message),
            send_auto_reply(form.name, form.email),
        )

        return {
            "success": True,
            "message": "Message sent successfully!" + (" Email notification sent." if email_sent else ""),
            "id": str(result.inserted_id),
            "email_sent": email_sent
        }

    except Exception as e:
        print("ERROR:", e)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save contact: {str(e)}"
        )


# ✅ GET is ADMIN ONLY - requires authentication
@router.get("/")
async def get_contact_info(current_user: dict = Depends(get_current_admin_user)):
    """Get contact information - ADMIN ONLY"""
    return {
        "email": "Rabif1820@gmail.com",
        "phone": "+923110853195"
    }


# ✅ GET all contacts - ADMIN ONLY
@router.get("/all")
async def get_all_contacts(current_user: dict = Depends(get_current_admin_user)):
    """Get all contacts - ADMIN ONLY"""
    contacts_collection = get_collection("contacts")
    if contacts_collection is None:
        return []
    
    contacts = await contacts_collection.find({}).sort("created_at", -1).to_list(length=100)
    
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