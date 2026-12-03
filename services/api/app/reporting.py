"""Tenant-scoped learner history and faculty reporting endpoints."""

import os
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import AuthContext, _engine, get_auth_context
from .models import Attempt, ClinicalCase, Cohort

router = APIRouter(tags=["learning reports"])

REPORTING_ROLES = {"faculty", "college_admin", "platform_admin"}


def _database() -> Session:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise HTTPException(status_code=503, detail="Database access is not configured.")
    return Session(_engine(database_url))


def _require_reporting_role(context: AuthContext) -> None:
    if context.role not in REPORTING_ROLES:
        raise HTTPException(status_code=403, detail="Your role cannot view learner reports.")


def _attempt_summary(attempt: Attempt, case: ClinicalCase | None) -> dict:
    return {
        "id": str(attempt.id),
        "case": {
            "id": str(attempt.case_id),
            "title": case.title if case else "Retired case",
            "specialty": case.specialty if case else None,
            "version": attempt.case_version,
        },
        "status": attempt.status,
        "score": attempt.score,
        "started_at": attempt.started_at,
        "completed_at": attempt.completed_at,
    }


@router.get("/v1/me/attempts")
def list_my_attempts(
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
    context: AuthContext = Depends(get_auth_context),
) -> dict:
    """Return only the signed-in learner's attempts, newest first."""
    with _database() as database:
        rows = database.execute(
            select(Attempt, ClinicalCase)
            .outerjoin(
                ClinicalCase,
                (ClinicalCase.id == Attempt.case_id)
                & (ClinicalCase.tenant_id == Attempt.tenant_id),
            )
            .where(
                Attempt.tenant_id == context.tenant_id,
                Attempt.user_id == context.user_id,
            )
            .order_by(Attempt.started_at.desc())
            .offset(offset)
            .limit(limit)
        ).all()
        return {
            "attempts": [_attempt_summary(attempt, case) for attempt, case in rows],
            "limit": limit,
            "offset": offset,
        }


def _tenant_attempt_rows(database: Session, tenant_id: str) -> list[tuple[Attempt, ClinicalCase | None]]:
    return database.execute(
        select(Attempt, ClinicalCase)
        .outerjoin(
            ClinicalCase,
            (ClinicalCase.id == Attempt.case_id)
            & (ClinicalCase.tenant_id == Attempt.tenant_id),
        )
        .where(Attempt.tenant_id == tenant_id)
        .order_by(Attempt.started_at.desc())
    ).all()


@router.get("/v1/reports/summary")
def tenant_summary(context: AuthContext = Depends(get_auth_context)) -> dict:
    _require_reporting_role(context)
    with _database() as database:
        rows = _tenant_attempt_rows(database, context.tenant_id)
        attempts = [attempt for attempt, _case in rows]
        completed = [attempt for attempt in attempts if attempt.status == "completed"]
        scores = [attempt.score for attempt in completed if attempt.score is not None]
        return {
            "attempts_total": len(attempts),
            "attempts_completed": len(completed),
            "attempts_in_progress": sum(
                attempt.status == "in_progress" for attempt in attempts
            ),
            "unique_learners": len({str(attempt.user_id) for attempt in attempts}),
            "average_completed_score": round(sum(scores) / len(scores), 2)
            if scores
            else None,
        }


@router.get("/v1/reports/cases")
def case_report(context: AuthContext = Depends(get_auth_context)) -> list[dict]:
    _require_reporting_role(context)
    with _database() as database:
        grouped: dict[str, dict] = {}
        for attempt, case in _tenant_attempt_rows(database, context.tenant_id):
            key = str(attempt.case_id)
            item = grouped.setdefault(
                key,
                {
                    "case_id": key,
                    "title": case.title if case else "Retired case",
                    "specialty": case.specialty if case else None,
                    "attempts_total": 0,
                    "attempts_completed": 0,
                    "average_completed_score": None,
                    "_scores": [],
                },
            )
            item["attempts_total"] += 1
            if attempt.status == "completed":
                item["attempts_completed"] += 1
                if attempt.score is not None:
                    item["_scores"].append(attempt.score)

        report = []
        for item in grouped.values():
            scores = item.pop("_scores")
            if scores:
                item["average_completed_score"] = round(sum(scores) / len(scores), 2)
            report.append(item)
        return sorted(report, key=lambda item: (-item["attempts_total"], item["title"]))


@router.get("/v1/reports/cohorts")
def cohort_report(context: AuthContext = Depends(get_auth_context)) -> list[dict]:
    """Return cohort-ready aggregates; unassigned attempts remain visible."""
    _require_reporting_role(context)
    with _database() as database:
        cohorts = {
            str(cohort.id): cohort.name
            for cohort in database.scalars(
                select(Cohort).where(Cohort.tenant_id == context.tenant_id)
            )
        }
        grouped: dict[str | None, dict] = {}
        for attempt, _case in _tenant_attempt_rows(database, context.tenant_id):
            cohort_id = str(attempt.cohort_id) if attempt.cohort_id else None
            item = grouped.setdefault(
                cohort_id,
                {
                    "cohort_id": cohort_id,
                    "cohort_name": cohorts.get(cohort_id, "Unassigned learners"),
                    "attempts_total": 0,
                    "attempts_completed": 0,
                    "unique_learners": set(),
                    "average_completed_score": None,
                    "_scores": [],
                },
            )
            item["attempts_total"] += 1
            item["unique_learners"].add(str(attempt.user_id))
            if attempt.status == "completed":
                item["attempts_completed"] += 1
                if attempt.score is not None:
                    item["_scores"].append(attempt.score)

        report = []
        for item in grouped.values():
            scores = item.pop("_scores")
            item["unique_learners"] = len(item["unique_learners"])
            if scores:
                item["average_completed_score"] = round(sum(scores) / len(scores), 2)
            report.append(item)
        return sorted(report, key=lambda item: item["cohort_name"])
