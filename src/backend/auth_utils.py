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

TOKEN_TTL_SECONDS = 60 * 60 * 12  # 12 hours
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
    """Sends a 6-digit OTP via SMTP when configured; returns False in local demo mode."""
    smtp_email = os.getenv("SMTP_EMAIL", "").strip()
    smtp_password = os.getenv("SMTP_APP_PASSWORD", "").strip()
    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587").strip() or 587)

    label = "Account Verification" if purpose == "signup" else "Password Reset"
    if not smtp_email or not smtp_password:
        print(f"[DEMO OTP] {label} code for {email} ({full_name}): {otp_code}")
        return False

    msg = EmailMessage()
    msg["Subject"] = f"NephroPulse {label} Code: {otp_code}"
    msg["From"] = smtp_email
    msg["To"] = email
    msg.set_content(
        f"Hello {full_name},\n\n"
        f"Your NephroPulse 6-digit {label.lower()} code is: {otp_code}\n"
        f"This code expires in 10 minutes.\n\n"
        f"If you did not request this code, please ignore this email.\n"
    )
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
