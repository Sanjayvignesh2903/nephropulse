"""Clinician Authentication, Email OTP Verification, Password Reset & Shared Notes Routes."""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import desc, or_
from sqlalchemy.orm import Session

from src.backend.auth_utils import (
    create_access_token,
    generate_otp_code,
    hash_otp,
    hash_password,
    send_otp_email,
    validate_password_policy,
    verify_access_token,
    verify_otp_hash,
    verify_password,
)
from src.backend.database import ClinicianRecord, OtpCodeRecord, PatientNoteRecord, PatientRecord, get_db

router = APIRouter(prefix="/api/v1", tags=["Clinician Auth & Collaboration"])


class ClinicianProfile(BaseModel):
    clinician_id: str
    full_name: str
    email: str
    mobile_number: str
    role: str
    is_verified: bool


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=128)
    role: str = Field(..., pattern="^(Nurse|Doctor)$")
    clinician_id: str = Field(..., min_length=3, max_length=32)
    email: str = Field(..., min_length=5, max_length=256)
    mobile_number: str = Field(..., min_length=10, max_length=15)
    password: str = Field(..., min_length=1, max_length=128)


class VerifyOtpRequest(BaseModel):
    email: str
    otp_code: str = Field(..., min_length=6, max_length=6)


class ResendOtpRequest(BaseModel):
    email: str
    purpose: str = Field("signup", pattern="^(signup|reset)$")


class LoginRequest(BaseModel):
    identifier: str = Field(..., min_length=2, max_length=256)
    password: str = Field(..., min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    clinician_id: str = Field(..., min_length=2, max_length=32)
    mobile_number: str = Field(..., min_length=10, max_length=15)


class ResetPasswordRequest(BaseModel):
    clinician_id: str = Field(..., min_length=2, max_length=32)
    otp_code: str = Field(..., min_length=6, max_length=6)
    new_password: str = Field(..., min_length=1, max_length=128)


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    clinician: ClinicianProfile


class OtpDispatchResponse(BaseModel):
    message: str
    email: str
    demo_mode: bool
    demo_otp_preview: Optional[str] = None


class PatientNoteCreate(BaseModel):
    note_text: str = Field(..., min_length=2, max_length=1500)
    entered_by_id: Optional[str] = None
    entered_by_name: Optional[str] = None
    entered_by_role: Optional[str] = None


class PatientNoteOut(BaseModel):
    id: int
    patient_id: str
    note_text: str
    entered_by_id: str
    entered_by_name: str
    entered_by_role: str
    created_at: datetime


def _digits_only(value: str) -> str:
    return re.sub(r"\D", "", value)


def _to_profile(record: ClinicianRecord) -> ClinicianProfile:
    return ClinicianProfile(
        clinician_id=record.clinician_id,
        full_name=record.full_name,
        email=record.email,
        mobile_number=record.mobile_number,
        role=record.role,
        is_verified=record.is_verified,
    )


def get_optional_clinician(authorization: Optional[str] = Header(default=None)) -> Optional[dict]:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization[7:].strip()
    return verify_access_token(token)


def _issue_otp(db: Session, record: ClinicianRecord, purpose: str) -> OtpDispatchResponse:
    # Invalidate older unused codes for this purpose
    db.query(OtpCodeRecord).filter(
        OtpCodeRecord.clinician_id == record.clinician_id,
        OtpCodeRecord.purpose == purpose,
        OtpCodeRecord.used == False,
    ).update({"used": True})

    code = generate_otp_code()
    expires = datetime.now(timezone.utc) + timedelta(minutes=10)
    db.add(
        OtpCodeRecord(
            clinician_id=record.clinician_id,
            email=record.email,
            purpose=purpose,
            code_hash=hash_otp(code),
            expires_at=expires,
            used=False,
        )
    )
    db.commit()

    sent = send_otp_email(record.email, record.full_name, code, purpose)
    return OtpDispatchResponse(
        message="Verification code sent to your registered email."
        if sent
        else "Local demo mode active — use the preview code below to verify.",
        email=record.email,
        demo_mode=not sent,
        demo_otp_preview=None if sent else code,
    )


@router.post("/auth/register", response_model=OtpDispatchResponse)
def register_clinician(payload: RegisterRequest, db: Session = Depends(get_db)):
    pw_err = validate_password_policy(payload.password)
    if pw_err:
        raise HTTPException(status_code=400, detail=pw_err)

    mobile = _digits_only(payload.mobile_number)
    if len(mobile) != 10:
        raise HTTPException(status_code=400, detail="Mobile number must contain exactly 10 digits.")

    cid = payload.clinician_id.strip().upper()
    email = payload.email.strip().lower()
    if "@" not in email or "." not in email:
        raise HTTPException(status_code=400, detail="Enter a valid email address.")

    existing = (
        db.query(ClinicianRecord)
        .filter(or_(ClinicianRecord.clinician_id == cid, ClinicianRecord.email == email))
        .first()
    )
    if existing is not None:
        if existing.is_verified:
            raise HTTPException(status_code=409, detail="An account with that Clinician ID or Email already exists.")
        existing.full_name = payload.full_name.strip()
        existing.role = payload.role
        existing.mobile_number = mobile
        existing.password_hash = hash_password(payload.password)
        db.commit()
        return _issue_otp(db, existing, "signup")

    record = ClinicianRecord(
        clinician_id=cid,
        full_name=payload.full_name.strip(),
        email=email,
        mobile_number=mobile,
        role=payload.role,
        password_hash=hash_password(payload.password),
        is_verified=False,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return _issue_otp(db, record, "signup")


@router.post("/auth/verify-otp", response_model=AuthTokenResponse)
def verify_signup_otp(payload: VerifyOtpRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    record = db.query(ClinicianRecord).filter(ClinicianRecord.email == email).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Account not found.")

    otp = (
        db.query(OtpCodeRecord)
        .filter(
            OtpCodeRecord.clinician_id == record.clinician_id,
            OtpCodeRecord.purpose == "signup",
            OtpCodeRecord.used == False,
        )
        .order_by(desc(OtpCodeRecord.created_at))
        .first()
    )
    if otp is None:
        raise HTTPException(status_code=400, detail="No active verification code found. Request a new code.")

    exp = otp.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Verification code expired. Please resend a new code.")

    if not verify_otp_hash(payload.otp_code.strip(), otp.code_hash):
        raise HTTPException(status_code=400, detail="Invalid 6-digit verification code.")

    otp.used = True
    record.is_verified = True
    db.commit()
    return AuthTokenResponse(access_token=create_access_token(record), clinician=_to_profile(record))


@router.post("/auth/resend-otp", response_model=OtpDispatchResponse)
def resend_otp(payload: ResendOtpRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    record = db.query(ClinicianRecord).filter(ClinicianRecord.email == email).first()
    if record is None:
        raise HTTPException(status_code=404, detail="No account found for that email address.")
    return _issue_otp(db, record, payload.purpose)


@router.post("/auth/login", response_model=AuthTokenResponse)
def login_clinician(payload: LoginRequest, db: Session = Depends(get_db)):
    ident = payload.identifier.strip()
    record = (
        db.query(ClinicianRecord)
        .filter(or_(ClinicianRecord.clinician_id == ident.upper(), ClinicianRecord.email == ident.lower()))
        .first()
    )
    if record is None or not verify_password(payload.password, record.password_hash):
        raise HTTPException(status_code=401, detail="Invalid Clinician ID/Email or Password.")
    if not record.is_verified:
        raise HTTPException(status_code=403, detail="Account email not verified yet. Complete OTP verification.")
    return AuthTokenResponse(access_token=create_access_token(record), clinician=_to_profile(record))


@router.get("/auth/me", response_model=ClinicianProfile)
def get_current_clinician(
    claims: Optional[dict] = Depends(get_optional_clinician),
    db: Session = Depends(get_db),
):
    if not claims:
        raise HTTPException(status_code=401, detail="Authentication required.")
    record = db.query(ClinicianRecord).filter(ClinicianRecord.clinician_id == claims["sub"]).first()
    if record is None:
        raise HTTPException(status_code=401, detail="Clinician account no longer exists.")
    return _to_profile(record)


@router.post("/auth/forgot-password", response_model=OtpDispatchResponse)
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    cid = payload.clinician_id.strip().upper()
    mobile = _digits_only(payload.mobile_number)
    record = db.query(ClinicianRecord).filter(ClinicianRecord.clinician_id == cid).first()
    if record is None or _digits_only(record.mobile_number) != mobile:
        raise HTTPException(status_code=404, detail="Clinician ID and registered mobile number do not match.")
    return _issue_otp(db, record, "reset")


@router.post("/auth/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    pw_err = validate_password_policy(payload.new_password)
    if pw_err:
        raise HTTPException(status_code=400, detail=pw_err)

    cid = payload.clinician_id.strip().upper()
    record = db.query(ClinicianRecord).filter(ClinicianRecord.clinician_id == cid).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Account not found.")

    otp = (
        db.query(OtpCodeRecord)
        .filter(
            OtpCodeRecord.clinician_id == cid,
            OtpCodeRecord.purpose == "reset",
            OtpCodeRecord.used == False,
        )
        .order_by(desc(OtpCodeRecord.created_at))
        .first()
    )
    if otp is None:
        raise HTTPException(status_code=400, detail="No active password reset code found.")

    exp = otp.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Reset code expired. Request a new code.")

    if not verify_otp_hash(payload.otp_code.strip(), otp.code_hash):
        raise HTTPException(status_code=400, detail="Invalid 6-digit reset code.")

    otp.used = True
    record.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password updated successfully. You can now sign in."}


@router.get("/patients/{patient_id}/notes", response_model=List[PatientNoteOut])
def list_patient_notes(patient_id: str, db: Session = Depends(get_db)):
    rows = (
        db.query(PatientNoteRecord)
        .filter(PatientNoteRecord.patient_id == patient_id)
        .order_by(desc(PatientNoteRecord.created_at), desc(PatientNoteRecord.id))
        .all()
    )
    return [
        PatientNoteOut(
            id=r.id,
            patient_id=r.patient_id,
            note_text=r.note_text,
            entered_by_id=r.entered_by_id,
            entered_by_name=r.entered_by_name,
            entered_by_role=r.entered_by_role,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.post("/patients/{patient_id}/notes", response_model=PatientNoteOut)
def add_patient_note(
    patient_id: str,
    payload: PatientNoteCreate,
    claims: Optional[dict] = Depends(get_optional_clinician),
    db: Session = Depends(get_db),
):
    if db.get(PatientRecord, patient_id) is None:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")

    entered_by_id = claims["sub"] if claims else (payload.entered_by_id or "RN-104")
    entered_by_name = claims["name"] if claims else (payload.entered_by_name or entered_by_id)
    entered_by_role = claims["role"] if claims else (payload.entered_by_role or "Nurse")

    record = PatientNoteRecord(
        patient_id=patient_id,
        note_text=payload.note_text.strip(),
        entered_by_id=entered_by_id,
        entered_by_name=entered_by_name,
        entered_by_role=entered_by_role,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return PatientNoteOut(
        id=record.id,
        patient_id=record.patient_id,
        note_text=record.note_text,
        entered_by_id=record.entered_by_id,
        entered_by_name=record.entered_by_name,
        entered_by_role=record.entered_by_role,
        created_at=record.created_at,
    )
