"""College-managed credentials for deployments without an institutional OIDC provider.

Passwords are salted PBKDF2 hashes. Date of birth is profile data only and is
never accepted as a password or returned to non-administrators.
"""

import base64
import hashlib
import hmac
import os
import secrets
from datetime import date, datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import AuthContext, _engine, get_auth_context
from .models import CollegeCredential, CollegeProfile, Membership, Tenant, User

router = APIRouter(tags=["college access"])
ADMIN_ROLES = {"college_admin", "platform_admin"}
VALID_ROLES = {"student", "faculty", "college_admin", "clinical_content_reviewer"}


def _database() -> Session:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise HTTPException(status_code=503, detail="Database access is not configured.")
    return Session(_engine(url))


def _secret() -> str:
    value = os.getenv("LOCAL_AUTH_SECRET")
    if not value or len(value) < 32:
        raise HTTPException(
            status_code=503,
            detail="Local college sign-in requires a 32-character secret.",
        )
    return value


def hash_password(value: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", value.encode(), salt, 310_000)
    return "pbkdf2_sha256$310000$%s$%s" % (
        base64.urlsafe_b64encode(salt).decode(),
        base64.urlsafe_b64encode(digest).decode(),
    )


def verify_password(value: str, encoded: str) -> bool:
    try:
        algorithm, rounds, salt, digest = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        calculated = hashlib.pbkdf2_hmac(
            "sha256", value.encode(), base64.urlsafe_b64decode(salt), int(rounds)
        )
        return hmac.compare_digest(calculated, base64.urlsafe_b64decode(digest))
    except (ValueError, TypeError):
        return False


class LoginInput(BaseModel):
    tenant_slug: str = Field(min_length=2, max_length=100)
    username: str = Field(min_length=2, max_length=80)
    password: str = Field(min_length=10, max_length=128)


class PersonInput(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    email: str | None = Field(default=None, max_length=320)
    roll_number: str = Field(min_length=2, max_length=80)
    temporary_password: str = Field(min_length=10, max_length=128)
    role: str = Field(pattern="^(student|faculty|college_admin|clinical_content_reviewer)$")
    date_of_birth: date | None = None
    phone_number: str | None = Field(default=None, max_length=30)
    class_name: str | None = Field(default=None, max_length=120)
    city: str | None = Field(default=None, max_length=120)


class PersonUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    role: str | None = Field(default=None, pattern="^(student|faculty|college_admin|clinical_content_reviewer)$")
    status: str | None = Field(default=None, pattern="^(active|suspended|revoked)$")
    phone_number: str | None = Field(default=None, max_length=30)
    class_name: str | None = Field(default=None, max_length=120)
    city: str | None = Field(default=None, max_length=120)
    temporary_password: str | None = Field(default=None, min_length=10, max_length=128)


def _summary(user: User, membership: Membership, profile: CollegeProfile | None) -> dict:
    return {
        "id": str(user.id), "name": user.display_name, "email": user.email,
        "role": membership.role, "status": membership.status,
        "roll_number": profile.roll_number if profile else None,
        "phone_number": profile.phone_number if profile else None,
        "class_name": profile.class_name if profile else None,
        "city": profile.city if profile else None,
    }


@router.post("/v1/local-auth/login")
def local_login(payload: LoginInput) -> dict:
    with _database() as db:
        tenant = db.scalar(select(Tenant).where(Tenant.slug == payload.tenant_slug, Tenant.status == "active"))
        if tenant is None:
            raise HTTPException(status_code=401, detail="Invalid college ID or password.")
        row = db.execute(
            select(CollegeCredential, Membership, User, CollegeProfile)
            .join(Membership, (Membership.tenant_id == CollegeCredential.tenant_id) & (Membership.user_id == CollegeCredential.user_id))
            .join(User, User.id == CollegeCredential.user_id)
            .outerjoin(CollegeProfile, (CollegeProfile.tenant_id == CollegeCredential.tenant_id) & (CollegeProfile.user_id == CollegeCredential.user_id))
            .where(CollegeCredential.tenant_id == tenant.id, CollegeCredential.username == payload.username, Membership.status == "active", User.status == "active")
        ).first()
        if not row or not verify_password(payload.password, row[0].password_hash):
            raise HTTPException(status_code=401, detail="Invalid college ID or password.")
        credential, membership, user, profile = row
        expires = datetime.now(timezone.utc) + timedelta(hours=8)
        token = jwt.encode({"kind": "local", "tenant_id": str(tenant.id), "user_id": str(user.id), "role": membership.role, "exp": expires}, _secret(), algorithm="HS256")
        return {"access_token": token, "expires_at": expires, "must_change_password": credential.must_change_password, "user": _summary(user, membership, profile), "tenant": {"id": str(tenant.id), "name": tenant.name, "slug": tenant.slug}}


@router.get("/v1/me")
def current_user(context: AuthContext = Depends(get_auth_context)) -> dict:
    with _database() as db:
        row = db.execute(select(User, Membership, CollegeProfile).join(Membership, Membership.user_id == User.id).outerjoin(CollegeProfile, (CollegeProfile.tenant_id == Membership.tenant_id) & (CollegeProfile.user_id == Membership.user_id)).where(Membership.tenant_id == context.tenant_id, Membership.user_id == context.user_id)).first()
        if row is None:
            raise HTTPException(status_code=404, detail="User not found")
        return _summary(*row)


def _admin(context: AuthContext) -> None:
    if context.role not in ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="College administrator access is required.")


@router.get("/v1/admin/people")
def list_people(context: AuthContext = Depends(get_auth_context)) -> list[dict]:
    _admin(context)
    with _database() as db:
        rows = db.execute(select(User, Membership, CollegeProfile).join(Membership, Membership.user_id == User.id).outerjoin(CollegeProfile, (CollegeProfile.tenant_id == Membership.tenant_id) & (CollegeProfile.user_id == Membership.user_id)).where(Membership.tenant_id == context.tenant_id).order_by(User.display_name)).all()
        return [_summary(*row) for row in rows]


@router.post("/v1/admin/people", status_code=201)
def create_person(payload: PersonInput, context: AuthContext = Depends(get_auth_context)) -> dict:
    _admin(context)
    with _database() as db:
        existing = db.scalar(select(CollegeCredential).where(CollegeCredential.tenant_id == context.tenant_id, CollegeCredential.username == payload.roll_number))
        if existing:
            raise HTTPException(status_code=409, detail="This college ID or roll number already exists.")
        user = User(oidc_issuer=f"local:{context.tenant_id}", oidc_subject=secrets.token_urlsafe(20), email=payload.email, display_name=payload.name)
        db.add(user); db.flush()
        membership = Membership(tenant_id=context.tenant_id, user_id=user.id, role=payload.role)
        profile = CollegeProfile(tenant_id=context.tenant_id, user_id=user.id, roll_number=payload.roll_number, date_of_birth=payload.date_of_birth, phone_number=payload.phone_number, class_name=payload.class_name, city=payload.city)
        credential = CollegeCredential(tenant_id=context.tenant_id, user_id=user.id, username=payload.roll_number, password_hash=hash_password(payload.temporary_password), must_change_password=True)
        db.add_all([membership, profile, credential]); db.commit()
        return _summary(user, membership, profile)


@router.patch("/v1/admin/people/{user_id}")
def update_person(user_id: str, payload: PersonUpdate, context: AuthContext = Depends(get_auth_context)) -> dict:
    _admin(context)
    with _database() as db:
        row = db.execute(select(User, Membership, CollegeProfile, CollegeCredential).join(Membership, Membership.user_id == User.id).outerjoin(CollegeProfile, (CollegeProfile.tenant_id == Membership.tenant_id) & (CollegeProfile.user_id == Membership.user_id)).outerjoin(CollegeCredential, (CollegeCredential.tenant_id == Membership.tenant_id) & (CollegeCredential.user_id == Membership.user_id)).where(Membership.tenant_id == context.tenant_id, Membership.user_id == user_id)).first()
        if row is None: raise HTTPException(status_code=404, detail="Person not found")
        user, membership, profile, credential = row
        if payload.name is not None: user.display_name = payload.name
        if payload.role is not None: membership.role = payload.role
        if payload.status is not None: membership.status = payload.status
        if profile:
            if payload.phone_number is not None: profile.phone_number = payload.phone_number
            if payload.class_name is not None: profile.class_name = payload.class_name
            if payload.city is not None: profile.city = payload.city
        if payload.temporary_password is not None and credential:
            credential.password_hash = hash_password(payload.temporary_password); credential.must_change_password = True
        db.commit(); return _summary(user, membership, profile)
