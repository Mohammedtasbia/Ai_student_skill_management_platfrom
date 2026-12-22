"""Authentication and registration service using Argon2id and JWT."""

import uuid

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    create_password_reset_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models import ActivityLog, StudentProfile, User
from app.schemas.auth import (
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserResponse,
)
from app.services.student_service import verify_academic_no_for_student
from fastapi import HTTPException, status
from jwt import PyJWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


def _to_user_response(user: User, full_name: str | None = None) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        role=user.role,
        is_active=user.is_active,
        is_demo=user.is_demo,
        full_name=full_name,
        created_at=user.created_at,
    )


async def register_student(db: AsyncSession, payload: RegisterRequest) -> TokenResponse:
    existing = await db.execute(select(User).where(User.email == payload.email.lower()))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    academic_no: str | None = None
    academic_no_verified = False
    if payload.academic_no and payload.academic_no.strip():
        academic_no, academic_no_verified = await verify_academic_no_for_student(
            db, payload.academic_no, user_email=payload.email.lower()
        )

    user = User(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        role="student",
        is_active=True,
        is_demo=False,
    )
    db.add(user)
    await db.flush()

    profile = StudentProfile(
        user_id=user.id,
        full_name=payload.full_name.strip(),
        academic_no=academic_no,
        academic_no_verified=academic_no_verified,
        university=payload.university,
        degree=payload.degree,
        major=payload.major,
        graduation_year=payload.graduation_year,
        interests=[],
        certifications=[],
        projects=[],
    )
    db.add(profile)
    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="account_registered",
            description="Registered new SkillVista AI student account",
            metadata_json={"role": "student"},
        )
    )
    await db.commit()
    await db.refresh(user)

    return TokenResponse(
        access_token=create_access_token(str(user.id), user.role),
        refresh_token=create_refresh_token(str(user.id), user.role),
        user=_to_user_response(user, profile.full_name),
    )


async def login_user(db: AsyncSession, payload: LoginRequest) -> TokenResponse:
    result = await db.execute(select(User).where(User.email == payload.email.lower()))
    user = result.scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated by an administrator.",
        )

    profile_res = await db.execute(
        select(StudentProfile.full_name).where(StudentProfile.user_id == user.id)
    )
    full_name = profile_res.scalar_one_or_none() or ("Administrator" if user.role == "admin" else None)

    return TokenResponse(
        access_token=create_access_token(str(user.id), user.role),
        refresh_token=create_refresh_token(str(user.id), user.role),
        user=_to_user_response(user, full_name),
    )


async def refresh_user_token(db: AsyncSession, refresh_token: str) -> TokenResponse:
    try:
        payload = decode_token(refresh_token)
    except PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        ) from exc

    if payload.get("type") != "refresh" or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token payload.",
        )

    user_id = uuid.UUID(str(payload["sub"]))
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive.",
        )

    profile_res = await db.execute(
        select(StudentProfile.full_name).where(StudentProfile.user_id == user.id)
    )
    full_name = profile_res.scalar_one_or_none()

    return TokenResponse(
        access_token=create_access_token(str(user.id), user.role),
        refresh_token=create_refresh_token(str(user.id), user.role),
        user=_to_user_response(user, full_name),
    )


async def request_password_reset(
    db: AsyncSession, payload: ForgotPasswordRequest
) -> ForgotPasswordResponse:
    settings = get_settings()
    result = await db.execute(select(User).where(User.email == payload.email.lower()))
    user = result.scalar_one_or_none()
    dev_token: str | None = None
    if user and user.is_active:
        token = create_password_reset_token(str(user.id))
        if settings.DEBUG or settings.APP_ENV == "development":
            dev_token = token

    return ForgotPasswordResponse(
        message="If an active account exists for that email, a password reset token has been generated.",
        reset_token=dev_token,
    )


async def reset_user_password(db: AsyncSession, payload: ResetPasswordRequest) -> dict:
    try:
        decoded = decode_token(payload.token)
    except PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token.",
        ) from exc

    if decoded.get("type") != "password_reset" or not decoded.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid password reset token.",
        )

    try:
        user_id = uuid.UUID(str(decoded["sub"]))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Malformed reset token subject.",
        ) from exc

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found or inactive.",
        )

    user.password_hash = hash_password(payload.new_password)
    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="password_reset",
            description="Password reset completed successfully",
            metadata_json={},
        )
    )
    await db.commit()
    return {"message": "Password has been reset successfully. You can now sign in."}
