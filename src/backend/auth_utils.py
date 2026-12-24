"""Stdlib-only authentication, PBKDF2 hashing, signed tokens, and SMTP OTP helpers."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import smtplib
import time
from email.message import EmailMessage
from typing import Any, Optional
from sqlalchemy.orm import Session

from src.backend.database import ClinicianRecord

TOKEN_TTL_SECONDS = 60 * 60 * 24 * 30  # 30 days persistent clinician session
PASSWORD_SPECIAL_RE = re.compile(r'[!@#$%^&*(),.?":{}|<>]')


def _get_secret() -> bytes:
    return os.getenv("JWT_SECRET", "nephropulse-local-clinical-secret-key").encode("utf-8")


def validate_password_policy(password: str) -> Optional[str]:
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    if not re.search(r"[A-Z]", password):
        return "Password must include at least 1 uppercase letter (A-Z)."
    if not re.search(r"[0-9]", password):
        return "Password must include at least 1 number (0-9)."
    if not PASSWORD_SPECIAL_RE.search(password):
        return "Password must include at least 1 special symbol (!@#$%^&*(),.?\":{}|<>)."
    return None


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, digest_hex = stored_hash.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except ValueError:
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return hmac.compare_digest(actual, expected)


def hash_otp(code: str) -> str:
    return hmac.new(_get_secret(), code.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_otp_hash(code: str, stored_hash: str) -> bool:
    return hmac.compare_digest(hash_otp(code), stored_hash)


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def create_access_token(clinician: ClinicianRecord) -> str:
    header = _b64encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode("utf-8"))
    payload_dict = {
        "sub": clinician.clinician_id,
        "name": clinician.full_name,
        "role": clinician.role,
        "email": clinician.email,
        "exp": int(time.time()) + TOKEN_TTL_SECONDS,
    }
    payload = _b64encode(json.dumps(payload_dict).encode("utf-8"))
    signing_input = f"{header}.{payload}".encode("ascii")
    sig = _b64encode(hmac.new(_get_secret(), signing_input, hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"


def verify_access_token(token: str) -> Optional[dict[str, Any]]:
    parts = token.split(".")
    if len(parts) != 3:
        return None
    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = _b64encode(hmac.new(_get_secret(), signing_input, hashlib.sha256).digest())
    if not hmac.compare_digest(sig_b64, expected_sig):
        return None
    try:
        payload = json.loads(_b64decode(payload_b64).decode("utf-8"))
    except Exception:
        return None
    if int(payload.get("exp", 0)) < int(time.time()):
        return None
    return payload


def generate_otp_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def send_otp_email(email: str, full_name: str, otp_code: str, purpose: str) -> bool:
    """Sends a 6-digit OTP via Brevo HTTPS API (preferred on Render) or SMTP.

    Returns True when dispatched via a real provider, or False in local demo mode.
    """
    label = "Account Verification" if purpose == "signup" else "Password Reset"
    subject = f"NephroPulse {label} Code: {otp_code}"
    text_body = (
        f"Hello {full_name},\n\n"
        f"Your NephroPulse 6-digit {label.lower()} code is: {otp_code}\n"
        f"This code expires in 10 minutes.\n\n"
        f"If you did not request this code, please ignore this email.\n"
    )

    # 1. Preferred: Brevo Transactional HTTPS API (works on Render where SMTP port 587 is blocked)
    brevo_api_key = os.getenv("BREVO_API_KEY", "").strip()
    brevo_sender_email = os.getenv("BREVO_SENDER_EMAIL", "").strip()
    brevo_sender_name = os.getenv("BREVO_SENDER_NAME", "NephroPulse").strip() or "NephroPulse"

    if brevo_api_key and brevo_sender_email:
        import httpx

        html_body = (
            f"<div style='font-family:Inter,Arial,sans-serif;max-width:480px;margin:0 auto;padding:24px;"
            f"border:1px solid #C8DCF0;border-radius:12px;background:#FFFFFF;color:#021024;'>"
            f"<h2 style='margin:0 0 8px;color:#052659;'>NephroPulse {label}</h2>"
            f"<p style='margin:0 0 16px;color:#334155;'>Hello {full_name},</p>"
            f"<p style='margin:0 0 12px;color:#334155;'>Use the 6-digit verification code below (valid for 10 minutes):</p>"
            f"<div style='font-size:28px;font-weight:700;letter-spacing:6px;text-align:center;"
            f"padding:14px;background:#EEF4FB;border-radius:8px;color:#052659;font-family:monospace;'>"
            f"{otp_code}</div>"
            f"<p style='margin:16px 0 0;font-size:12px;color:#475569;'>"
            f"If you did not request this code, you can safely ignore this email.</p></div>"
        )
        try:
            resp = httpx.post(
                "https://api.brevo.com/v3/smtp/email",
                headers={
                    "accept": "application/json",
                    "api-key": brevo_api_key,
                    "content-type": "application/json",
                },
                json={
                    "sender": {"name": brevo_sender_name, "email": brevo_sender_email},
                    "to": [{"email": email, "name": full_name}],
                    "subject": subject,
                    "textContent": text_body,
                    "htmlContent": html_body,
                },
                timeout=12.0,
            )
            if 200 <= resp.status_code < 300:
                print(f"[BREVO OTP] Sent {label} email to {email} (status {resp.status_code}).")
                return True
            print(f"[BREVO OTP ERROR] status={resp.status_code} body={resp.text}")
            return False
        except Exception as exc:
            print(f"[BREVO OTP ERROR] Failed to send email to {email}: {exc}")
            return False

    # 2. Fallback: Standard SMTP (local or hosts allowing outbound port 587)
    smtp_email = os.getenv("SMTP_EMAIL", "").strip()
    smtp_password = os.getenv("SMTP_APP_PASSWORD", "").strip()
    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587").strip() or 587)

    if not smtp_email or not smtp_password:
        print(f"[DEMO OTP] {label} code for {email} ({full_name}): {otp_code}")
        return False

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = smtp_email
    msg["To"] = email
    msg.set_content(text_body)
    with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
        server.starttls()
        server.login(smtp_email, smtp_password)
        server.send_message(msg)
    return True


def seed_demo_clinicians(db: Session) -> int:
    """Idempotently seeds Nurse RN-104 and Doctor DR-208 demo accounts."""
    demo_accounts = [
        {
            "clinician_id": "RN-104",
            "full_name": "Priya Sharma",
            "email": "priya.nurse@nephropulse.org",
            "mobile_number": "9876543210",
            "role": "Nurse",
            "password": "Nurse@1040",
        },
        {
            "clinician_id": "DR-208",
            "full_name": "Dr. Arjun Mehta",
            "email": "arjun.md@nephropulse.org",
            "mobile_number": "9876501234",
            "role": "Doctor",
            "password": "Doctor@2080",
        },
    ]
    created = 0
    for acct in demo_accounts:
        existing = db.query(ClinicianRecord).filter(ClinicianRecord.clinician_id == acct["clinician_id"]).first()
        if existing is not None:
            continue
        db.add(
            ClinicianRecord(
                clinician_id=acct["clinician_id"],
                full_name=acct["full_name"],
                email=acct["email"],
                mobile_number=acct["mobile_number"],
                role=acct["role"],
                password_hash=hash_password(acct["password"]),
                is_verified=True,
            )
        )
        created += 1
    if created > 0:
        db.commit()
    return created
