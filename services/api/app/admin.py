"""Tenant-scoped faculty workflows for versioned simulation content."""

import os
from datetime import date, datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import AuthContext, _engine, get_auth_context
from .models import AuditLog, ClinicalCase, ProtocolPack

router = APIRouter(prefix="/v1/admin", tags=["content administration"])

AUTHOR_ROLES = {"faculty", "college_admin", "clinical_content_reviewer", "platform_admin"}
REVIEWER_ROLES = {"college_admin", "clinical_content_reviewer", "platform_admin"}


class ProtocolPackCreate(BaseModel):
    version: str = Field(min_length=1, max_length=80)
    title: str = Field(min_length=1, max_length=200)
    jurisdiction_code: str = Field(default="IN", min_length=1, max_length=20)
    source_references: list[dict[str, str]] = Field(default_factory=list)


class ClinicalCaseCreate(BaseModel):
    protocol_pack_id: str
    slug: str = Field(min_length=1, max_length=120)
    case_version: str = Field(min_length=1, max_length=80)
    title: str = Field(min_length=1, max_length=200)
    specialty: str = Field(min_length=1, max_length=120)
    duration_minutes: int = Field(gt=0)
    content: dict
    source_references: list[dict[str, str]] = Field(default_factory=list)


def _require_role(context: AuthContext, allowed_roles: set[str]) -> None:
    if context.role not in allowed_roles:
        raise HTTPException(status_code=403, detail="Your role cannot manage clinical content.")


def _database() -> Session:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise HTTPException(status_code=503, detail="Database access is not configured.")
    return Session(_engine(database_url))


def _parse_id(value: str, resource: str) -> str:
    try:
        return str(UUID(value))
    except ValueError as error:
        raise HTTPException(status_code=404, detail=f"{resource} not found") from error


def _audit(
    database: Session,
    context: AuthContext,
    event_type: str,
    resource_type: str,
    resource_id: str,
) -> None:
    database.add(
        AuditLog(
            tenant_id=context.tenant_id,
            actor_user_id=context.user_id,
            actor_type="user",
            event_type=event_type,
            resource_type=resource_type,
            resource_id=resource_id,
        )
    )


def _pack_summary(pack: ProtocolPack) -> dict:
    return {
        "id": str(pack.id),
        "version": pack.version,
        "title": pack.title,
        "status": pack.status,
        "review_status": pack.review_status,
        "effective_date": pack.effective_date,
    }


def _case_summary(case: ClinicalCase) -> dict:
    return {
        "id": str(case.id),
        "protocol_pack_id": str(case.protocol_pack_id),
        "slug": case.slug,
        "case_version": case.case_version,
        "title": case.title,
        "specialty": case.specialty,
        "duration_minutes": case.duration_minutes,
        "status": case.status,
        "review_status": case.review_status,
        "effective_date": case.effective_date,
    }


@router.get("/protocol-packs")
def list_protocol_packs(context: AuthContext = Depends(get_auth_context)) -> list[dict]:
    _require_role(context, AUTHOR_ROLES)
    with _database() as database:
        packs = database.scalars(
            select(ProtocolPack)
            .where(ProtocolPack.tenant_id == context.tenant_id)
            .order_by(ProtocolPack.created_at.desc())
        )
        return [_pack_summary(pack) for pack in packs]


@router.post("/protocol-packs", status_code=201)
def create_protocol_pack(
    payload: ProtocolPackCreate, context: AuthContext = Depends(get_auth_context)
) -> dict:
    _require_role(context, AUTHOR_ROLES)
    with _database() as database:
        pack = ProtocolPack(
            tenant_id=context.tenant_id,
            version=payload.version,
            title=payload.title,
            jurisdiction_code=payload.jurisdiction_code,
            source_references=payload.source_references,
            change_history=[{"event": "created", "at": datetime.now(timezone.utc).isoformat()}],
        )
        database.add(pack)
        database.flush()
        _audit(database, context, "protocol_pack.created", "protocol_pack", str(pack.id))
        database.commit()
        return _pack_summary(pack)


@router.post("/protocol-packs/{pack_id}/submit-review")
def submit_protocol_pack_for_review(
    pack_id: str, context: AuthContext = Depends(get_auth_context)
) -> dict:
    _require_role(context, AUTHOR_ROLES)
    with _database() as database:
        pack = database.scalar(
            select(ProtocolPack).where(
                ProtocolPack.id == _parse_id(pack_id, "Protocol pack"),
                ProtocolPack.tenant_id == context.tenant_id,
            )
        )
        if pack is None:
            raise HTTPException(status_code=404, detail="Protocol pack not found")
        if pack.status != "draft":
            raise HTTPException(status_code=409, detail="Only draft protocol packs can be submitted.")
        pack.status, pack.review_status = "in_review", "in_review"
        pack.change_history = [
            *pack.change_history,
            {"event": "submitted_for_review", "at": datetime.now(timezone.utc).isoformat()},
        ]
        _audit(database, context, "protocol_pack.submitted", "protocol_pack", str(pack.id))
        database.commit()
        return _pack_summary(pack)


@router.post("/protocol-packs/{pack_id}/publish")
def publish_protocol_pack(
    pack_id: str, context: AuthContext = Depends(get_auth_context)
) -> dict:
    _require_role(context, REVIEWER_ROLES)
    with _database() as database:
        pack = database.scalar(
            select(ProtocolPack).where(
                ProtocolPack.id == _parse_id(pack_id, "Protocol pack"),
                ProtocolPack.tenant_id == context.tenant_id,
            )
        )
        if pack is None:
            raise HTTPException(status_code=404, detail="Protocol pack not found")
        if pack.status != "in_review":
            raise HTTPException(status_code=409, detail="Only in-review protocol packs can be published.")
        pack.status, pack.review_status = "published", "approved"
        pack.effective_date = date.today()
        pack.reviewed_by_user_id = context.user_id
        pack.reviewed_at = datetime.now(timezone.utc)
        pack.change_history = [
            *pack.change_history,
            {"event": "published", "at": pack.reviewed_at.isoformat()},
        ]
        _audit(database, context, "protocol_pack.published", "protocol_pack", str(pack.id))
        database.commit()
        return _pack_summary(pack)


@router.get("/cases")
def list_cases(context: AuthContext = Depends(get_auth_context)) -> list[dict]:
    _require_role(context, AUTHOR_ROLES)
    with _database() as database:
        cases = database.scalars(
            select(ClinicalCase)
            .where(ClinicalCase.tenant_id == context.tenant_id)
            .order_by(ClinicalCase.created_at.desc())
        )
        return [_case_summary(case) for case in cases]


@router.post("/cases", status_code=201)
def create_case(
    payload: ClinicalCaseCreate, context: AuthContext = Depends(get_auth_context)
) -> dict:
    _require_role(context, AUTHOR_ROLES)
    with _database() as database:
        pack = database.scalar(
            select(ProtocolPack).where(
                ProtocolPack.id == _parse_id(payload.protocol_pack_id, "Protocol pack"),
                ProtocolPack.tenant_id == context.tenant_id,
            )
        )
        if pack is None:
            raise HTTPException(status_code=404, detail="Protocol pack not found")
        case = ClinicalCase(
            tenant_id=context.tenant_id,
            protocol_pack_id=pack.id,
            slug=payload.slug,
            case_version=payload.case_version,
            protocol_pack_version=pack.version,
            title=payload.title,
            specialty=payload.specialty,
            duration_minutes=payload.duration_minutes,
            content=payload.content,
            source_references=payload.source_references,
            change_history=[{"event": "created", "at": datetime.now(timezone.utc).isoformat()}],
        )
        database.add(case)
        database.flush()
        _audit(database, context, "clinical_case.created", "clinical_case", str(case.id))
        database.commit()
        return _case_summary(case)


@router.post("/cases/{case_id}/submit-review")
def submit_case_for_review(
    case_id: str, context: AuthContext = Depends(get_auth_context)
) -> dict:
    _require_role(context, AUTHOR_ROLES)
    with _database() as database:
        case = database.scalar(
            select(ClinicalCase).where(
                ClinicalCase.id == _parse_id(case_id, "Case"),
                ClinicalCase.tenant_id == context.tenant_id,
            )
        )
        if case is None:
            raise HTTPException(status_code=404, detail="Case not found")
        if case.status != "draft":
            raise HTTPException(status_code=409, detail="Only draft cases can be submitted.")
        case.status, case.review_status = "in_review", "in_review"
        case.change_history = [
            *case.change_history,
            {"event": "submitted_for_review", "at": datetime.now(timezone.utc).isoformat()},
        ]
        _audit(database, context, "clinical_case.submitted", "clinical_case", str(case.id))
        database.commit()
        return _case_summary(case)


@router.post("/cases/{case_id}/publish")
def publish_case(case_id: str, context: AuthContext = Depends(get_auth_context)) -> dict:
    _require_role(context, REVIEWER_ROLES)
    with _database() as database:
        case = database.scalar(
            select(ClinicalCase)
            .where(
                ClinicalCase.id == _parse_id(case_id, "Case"),
                ClinicalCase.tenant_id == context.tenant_id,
            )
        )
        if case is None:
            raise HTTPException(status_code=404, detail="Case not found")
        if case.status != "in_review":
            raise HTTPException(status_code=409, detail="Only in-review cases can be published.")
        pack = database.scalar(
            select(ProtocolPack).where(
                ProtocolPack.id == case.protocol_pack_id,
                ProtocolPack.tenant_id == context.tenant_id,
                ProtocolPack.status == "published",
                ProtocolPack.review_status == "approved",
            )
        )
        if pack is None:
            raise HTTPException(
                status_code=409,
                detail="Publish the approved protocol pack before publishing this case.",
            )
        case.status, case.review_status = "published", "approved"
        case.effective_date = date.today()
        case.reviewed_by_user_id = context.user_id
        case.reviewed_at = datetime.now(timezone.utc)
        case.change_history = [
            *case.change_history,
            {"event": "published", "at": case.reviewed_at.isoformat()},
        ]
        _audit(database, context, "clinical_case.published", "clinical_case", str(case.id))
        database.commit()
        return _case_summary(case)
