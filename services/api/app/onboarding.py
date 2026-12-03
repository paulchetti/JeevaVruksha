"""Institution bootstrap, invitation, and membership administration endpoints."""

import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import AuthContext, _decode_access_token, _engine, get_auth_context
from .models import AuditLog, Invitation, Membership, Tenant, User

router = APIRouter(prefix="/v1/admin", tags=["institution administration"])

ADMIN_ROLES = {"college_admin", "platform_admin"}
MEMBERSHIP_ROLES = {
    "student",
    "faculty",
    "college_admin",
    "clinical_content_reviewer",
}


class InvitationCreate(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    role: str = Field(pattern="^(student|faculty|college_admin|clinical_content_reviewer)$")
    expires_in_hours: int = Field(default=168, ge=1, le=24 * 30)


class InvitationAccept(BaseModel):
    token: str = Field(min_length=32, max_length=256)


class MembershipUpdate(BaseModel):
    role: str | None = Field(
        default=None,
        pattern="^(student|faculty|college_admin|clinical_content_reviewer)$",
    )
    status: str | None = Field(default=None, pattern="^(active|suspended|revoked)$")


def _database() -> Session:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise HTTPException(status_code=503, detail="Database access is not configured.")
    return Session(_engine(database_url))


def _require_admin(context: AuthContext) -> None:
    if context.role not in ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Institution administrator access is required.")


def _parse_id(value: str, resource: str) -> str:
    try:
        return str(UUID(value))
    except ValueError as error:
        raise HTTPException(status_code=404, detail=f"{resource} not found") from error


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def _audit(
    database: Session,
    *,
    tenant_id: str | None,
    actor_user_id: str | None,
    actor_type: str,
    event_type: str,
    resource_type: str | None = None,
    resource_id: str | None = None,
    metadata: dict | None = None,
) -> None:
    database.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_user_id=actor_user_id,
            actor_type=actor_type,
            event_type=event_type,
            resource_type=resource_type,
            resource_id=resource_id,
            metadata_json=metadata or {},
        )
    )


def _invitation_summary(invitation: Invitation) -> dict:
    now = datetime.now(timezone.utc)
    if invitation.accepted_at:
        state = "accepted"
    elif _as_utc(invitation.expires_at) <= now:
        state = "expired"
    else:
        state = "pending"
    return {
        "id": str(invitation.id),
        "email": invitation.email,
        "role": invitation.role,
        "state": state,
        "expires_at": invitation.expires_at,
        "accepted_at": invitation.accepted_at,
        "created_at": invitation.created_at,
    }


@router.get("/members")
def list_members(context: AuthContext = Depends(get_auth_context)) -> list[dict]:
    _require_admin(context)
    with _database() as database:
        rows = database.execute(
            select(Membership, User)
            .join(User, User.id == Membership.user_id)
            .where(Membership.tenant_id == context.tenant_id)
            .order_by(User.email, User.display_name)
        ).all()
        return [
            {
                "user_id": str(user.id),
                "email": user.email,
                "display_name": user.display_name,
                "user_status": user.status,
                "role": membership.role,
                "membership_status": membership.status,
                "created_at": membership.created_at,
            }
            for membership, user in rows
        ]


@router.patch("/members/{user_id}")
def update_member(
    user_id: str,
    payload: MembershipUpdate,
    context: AuthContext = Depends(get_auth_context),
) -> dict:
    _require_admin(context)
    if payload.role is None and payload.status is None:
        raise HTTPException(status_code=422, detail="Provide a role or membership status.")
    target_id = _parse_id(user_id, "Member")
    with _database() as database:
        membership = database.scalar(
            select(Membership).where(
                Membership.tenant_id == context.tenant_id,
                Membership.user_id == target_id,
            )
        )
        if membership is None:
            raise HTTPException(status_code=404, detail="Member not found")
        if target_id == context.user_id and payload.status in {"suspended", "revoked"}:
            raise HTTPException(status_code=409, detail="You cannot suspend or revoke your own access.")
        removes_final_admin = membership.role == "college_admin" and (
            payload.status in {"suspended", "revoked"}
            or (payload.role is not None and payload.role != "college_admin")
        )
        if removes_final_admin:
            remaining_admins = database.scalar(
                select(Membership.user_id)
                .where(
                    Membership.tenant_id == context.tenant_id,
                    Membership.role == "college_admin",
                    Membership.status == "active",
                    Membership.user_id != target_id,
                )
                .limit(1)
            )
            if remaining_admins is None:
                raise HTTPException(
                    status_code=409,
                    detail="An institution must retain at least one active college administrator.",
                )
        if payload.role:
            membership.role = payload.role
        if payload.status:
            membership.status = payload.status
        _audit(
            database,
            tenant_id=context.tenant_id,
            actor_user_id=context.user_id,
            actor_type="user",
            event_type="membership.updated",
            resource_type="membership",
            resource_id=target_id,
            metadata={"role": membership.role, "status": membership.status},
        )
        database.commit()
        return {
            "user_id": target_id,
            "role": membership.role,
            "membership_status": membership.status,
        }


@router.get("/invitations")
def list_invitations(context: AuthContext = Depends(get_auth_context)) -> list[dict]:
    _require_admin(context)
    with _database() as database:
        invitations = database.scalars(
            select(Invitation)
            .where(Invitation.tenant_id == context.tenant_id)
            .order_by(Invitation.created_at.desc())
        )
        return [_invitation_summary(invitation) for invitation in invitations]


@router.post("/invitations", status_code=201)
def create_invitation(
    payload: InvitationCreate, context: AuthContext = Depends(get_auth_context)
) -> dict:
    _require_admin(context)
    email = str(payload.email).lower()
    with _database() as database:
        existing_member = database.scalar(
            select(Membership.user_id)
            .join(User, User.id == Membership.user_id)
            .where(Membership.tenant_id == context.tenant_id, User.email == email)
        )
        if existing_member is not None:
            raise HTTPException(status_code=409, detail="This person is already a member.")
        token = secrets.token_urlsafe(32)
        invitation = Invitation(
            tenant_id=context.tenant_id,
            email=email,
            role=payload.role,
            token_digest=_digest(token),
            invited_by_user_id=context.user_id,
            expires_at=datetime.now(timezone.utc).replace(microsecond=0)
            + timedelta(hours=payload.expires_in_hours),
        )
        database.add(invitation)
        database.flush()
        _audit(
            database,
            tenant_id=context.tenant_id,
            actor_user_id=context.user_id,
            actor_type="user",
            event_type="invitation.created",
            resource_type="invitation",
            resource_id=str(invitation.id),
            metadata={"email": email, "role": payload.role},
        )
        database.commit()
        return {**_invitation_summary(invitation), "token": token}


@router.delete("/invitations/{invitation_id}", status_code=204)
def revoke_invitation(
    invitation_id: str, context: AuthContext = Depends(get_auth_context)
) -> None:
    _require_admin(context)
    with _database() as database:
        invitation = database.scalar(
            select(Invitation).where(
                Invitation.id == _parse_id(invitation_id, "Invitation"),
                Invitation.tenant_id == context.tenant_id,
            )
        )
        if invitation is None:
            raise HTTPException(status_code=404, detail="Invitation not found")
        if invitation.accepted_at:
            raise HTTPException(status_code=409, detail="Accepted invitations cannot be revoked.")
        _audit(
            database,
            tenant_id=context.tenant_id,
            actor_user_id=context.user_id,
            actor_type="user",
            event_type="invitation.revoked",
            resource_type="invitation",
            resource_id=str(invitation.id),
            metadata={"email": invitation.email},
        )
        database.delete(invitation)
        database.commit()


def _invitation_claims(authorization: str | None) -> dict:
    if not authorization:
        raise HTTPException(status_code=401, detail="Institutional sign-in is required.")
    scheme, separator, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not separator or not token.strip():
        raise HTTPException(status_code=401, detail="Institutional sign-in is required.")
    return _decode_access_token(token.strip())


@router.post("/invitations/accept")
def accept_invitation(
    payload: InvitationAccept,
    authorization: str | None = Header(default=None),
) -> dict:
    claims = _invitation_claims(authorization)
    email_claim = claims.get("email")
    if not isinstance(email_claim, str) or not email_claim.strip():
        raise HTTPException(status_code=403, detail="Your institutional identity has no verified email.")
    email = email_claim.strip().lower()
    with _database() as database:
        invitation = database.scalar(
            select(Invitation).where(Invitation.token_digest == _digest(payload.token))
        )
        if invitation is None or invitation.accepted_at:
            raise HTTPException(status_code=404, detail="Invitation is invalid or already used.")
        if _as_utc(invitation.expires_at) <= datetime.now(timezone.utc):
            raise HTTPException(status_code=410, detail="Invitation has expired.")
        if invitation.email.lower() != email:
            raise HTTPException(status_code=403, detail="This invitation is for a different email address.")
        user = database.scalar(
            select(User).where(
                User.oidc_issuer == claims["iss"], User.oidc_subject == claims["sub"]
            )
        )
        if user is None:
            user = User(
                oidc_issuer=claims["iss"],
                oidc_subject=claims["sub"],
                email=email,
                display_name=claims.get("name") or claims.get("preferred_username"),
            )
            database.add(user)
            database.flush()
        elif user.status != "active":
            raise HTTPException(status_code=403, detail="This account is disabled.")
        membership = database.get(
            Membership, {"tenant_id": invitation.tenant_id, "user_id": user.id}
        )
        if membership is None:
            membership = Membership(
                tenant_id=invitation.tenant_id,
                user_id=user.id,
                role=invitation.role,
            )
            database.add(membership)
        elif membership.status != "active":
            membership.status = "active"
            membership.role = invitation.role
        invitation.accepted_at = datetime.now(timezone.utc)
        _audit(
            database,
            tenant_id=invitation.tenant_id,
            actor_user_id=user.id,
            actor_type="user",
            event_type="invitation.accepted",
            resource_type="invitation",
            resource_id=str(invitation.id),
        )
        database.commit()
        return {
            "tenant_id": str(invitation.tenant_id),
            "user_id": str(user.id),
            "role": membership.role,
        }
