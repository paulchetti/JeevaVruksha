import os
from datetime import datetime, timezone
from typing import Annotated
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .admin import router as admin_router
from .auth import AuthContext, _engine, get_auth_context
from .models import Attempt, AttemptEvent, ClinicalCase
from .onboarding import router as onboarding_router
from .local_access import router as local_access_router
from .persistence import (
    find_attempt,
    next_sequence_number,
    persist_assessment,
    persist_message,
    persist_test_order,
    published_case,
    record_action as persist_action,
    session_from_attempt,
)
from .reporting import router as reporting_router
from .simulation import Action, CaseSession, cardiac_arrest_case, demo_case, demo_cases

load_dotenv()

app = FastAPI(title="DaignoSim API", version="0.1.0")
app.include_router(admin_router)
app.include_router(onboarding_router)
app.include_router(local_access_router)
app.include_router(reporting_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def apply_security_headers(request: Request, call_next):
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            too_large = int(content_length) > 1_048_576
        except ValueError:
            too_large = True
        if too_large:
            return JSONResponse(
                status_code=413, content={"detail": "Request body is too large."}
            )
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response

sessions: dict[str, CaseSession] = {}
attempts_by_idempotency_key: dict[tuple[str, str, str], str] = {}


class ActionRequest(BaseModel):
    action_id: str
    reasoning: str | None = None
    idempotency_key: str | None = None


class ConversationRequest(BaseModel):
    message: str


class TestOrderRequest(BaseModel):
    test_id: str


class AssessmentRequest(BaseModel):
    diagnosis: str
    plan: str = ""


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "daignosim-api"}


@app.get("/ready")
def readiness() -> dict[str, str]:
    """Readiness probe: production requires a reachable persistent database."""
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        if os.getenv("APP_ENV", "production").lower() == "production":
            raise HTTPException(status_code=503, detail="Database access is not configured.")
        return {"status": "ready", "storage": "in_memory_demo"}
    try:
        with Session(_engine(database_url)) as database:
            database.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        raise HTTPException(status_code=503, detail="Database is not ready.") from error
    return {"status": "ready", "storage": "postgresql"}


@app.get("/v1/cases")
def list_cases(context: AuthContext = Depends(get_auth_context)) -> list[dict]:
    def demo_case_summaries() -> list[dict]:
        return [
            {
                "id": case.id,
                "title": case.title,
                "specialty": case.specialty,
                "duration_minutes": case.duration_minutes,
                "patient_name": case.patient.get("name"),
                "patient_age": case.patient.get("age"),
                "patient_sex": case.patient.get("sex"),
                "chief_complaint": case.patient.get("chief_complaint"),
                "difficulty": case.difficulty,
                "setting": case.setting,
            }
            for case in demo_cases()
        ]

    database_url = os.getenv("DATABASE_URL")
    if database_url:
        with Session(_engine(database_url)) as database:
            cases = database.scalars(
                select(ClinicalCase).where(
                    ClinicalCase.tenant_id == context.tenant_id,
                    ClinicalCase.status == "published",
                    ClinicalCase.review_status == "approved",
                )
            )
            published_cases = [
                {
                    "id": str(case.id),
                    "title": case.title,
                    "specialty": case.specialty,
                    "duration_minutes": case.duration_minutes,
                }
                for case in cases
            ]
            if published_cases:
                return published_cases
    if os.getenv("APP_ENV", "production").lower() != "production":
        return demo_case_summaries()
    return []


@app.post("/v1/cases/{case_id}/attempts")
def start_attempt(
    case_id: str,
    context: AuthContext = Depends(get_auth_context),
    idempotency_key: Annotated[
        str | None, Header(alias="Idempotency-Key")
    ] = None,
) -> dict:
    database_url = os.getenv("DATABASE_URL")
    if database_url and demo_case(case_id) is None:
        key = idempotency_key or str(uuid4())
        with Session(_engine(database_url)) as database:
            existing = database.scalar(
                select(Attempt).where(
                    Attempt.tenant_id == context.tenant_id,
                    Attempt.user_id == context.user_id,
                    Attempt.idempotency_key == key,
                )
            )
            if existing is not None:
                case = published_case(database, context.tenant_id, str(existing.case_id))
                return session_from_attempt(database, existing, case).public_state()
            case = published_case(database, context.tenant_id, case_id)
            attempt = Attempt(
                tenant_id=context.tenant_id,
                user_id=context.user_id,
                case_id=case.id,
                case_version=case.case_version,
                protocol_pack_version=case.protocol_pack_version,
                idempotency_key=key,
            )
            database.add(attempt)
            database.commit()
            database.refresh(attempt)
            return session_from_attempt(database, attempt, case).public_state()

    case = demo_case(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    if idempotency_key:
        key = (context.tenant_id, context.user_id, idempotency_key)
        existing_attempt_id = attempts_by_idempotency_key.get(key)
        if existing_attempt_id:
            return sessions[existing_attempt_id].public_state()
    session = CaseSession.new(
        case=case, tenant_id=context.tenant_id, user_id=context.user_id
    )
    sessions[session.id] = session
    if idempotency_key:
        attempts_by_idempotency_key[(context.tenant_id, context.user_id, idempotency_key)] = session.id
    return session.public_state()


@app.post("/v1/attempts/{attempt_id}/actions")
def record_action(
    attempt_id: str,
    payload: ActionRequest,
    context: AuthContext = Depends(get_auth_context),
) -> dict:
    database_url = os.getenv("DATABASE_URL")
    if database_url and attempt_id not in sessions:
        key = payload.idempotency_key or str(uuid4())
        with Session(_engine(database_url)) as database:
            attempt = find_attempt(
                database,
                attempt_id=attempt_id,
                tenant_id=context.tenant_id,
                user_id=context.user_id,
            )
            case = published_case(database, context.tenant_id, str(attempt.case_id))
            return persist_action(
                database,
                attempt=attempt,
                case=case,
                action=Action(action_id=payload.action_id, reasoning=payload.reasoning),
                idempotency_key=key,
            )

    session = sessions.get(attempt_id)
    if (
        not session
        or session.tenant_id != context.tenant_id
        or session.user_id != context.user_id
    ):
        raise HTTPException(status_code=404, detail="Attempt not found")
    if session.status != "in_progress":
        raise HTTPException(status_code=409, detail="This attempt has already been completed.")
    return session.apply(
        Action(action_id=payload.action_id, reasoning=payload.reasoning),
        idempotency_key=payload.idempotency_key,
    )


@app.post("/v1/attempts/{attempt_id}/messages")
def message_patient(
    attempt_id: str,
    payload: ConversationRequest,
    context: AuthContext = Depends(get_auth_context),
) -> dict:
    database_url = os.getenv("DATABASE_URL")
    if database_url and attempt_id not in sessions:
        message = payload.message.strip()
        if not message:
            raise HTTPException(status_code=422, detail="Enter a question for the patient.")
        with Session(_engine(database_url)) as database:
            attempt = find_attempt(database, attempt_id=attempt_id, tenant_id=context.tenant_id, user_id=context.user_id)
            case = published_case(database, context.tenant_id, str(attempt.case_id))
            return persist_message(database, attempt=attempt, case=case, message=message)
    session = sessions.get(attempt_id)
    if (
        not session
        or session.tenant_id != context.tenant_id
        or session.user_id != context.user_id
    ):
        raise HTTPException(status_code=404, detail="Attempt not found")
    if session.status != "in_progress":
        raise HTTPException(status_code=409, detail="This attempt has already been completed.")
    message = payload.message.strip()
    if not message:
        raise HTTPException(status_code=422, detail="Enter a question for the patient.")
    return session.respond(message)


@app.post("/v1/attempts/{attempt_id}/orders")
def order_test(
    attempt_id: str,
    payload: TestOrderRequest,
    context: AuthContext = Depends(get_auth_context),
) -> dict:
    database_url = os.getenv("DATABASE_URL")
    if database_url and attempt_id not in sessions:
        with Session(_engine(database_url)) as database:
            attempt = find_attempt(database, attempt_id=attempt_id, tenant_id=context.tenant_id, user_id=context.user_id)
            case = published_case(database, context.tenant_id, str(attempt.case_id))
            return persist_test_order(database, attempt=attempt, case=case, test_id=payload.test_id)
    session = sessions.get(attempt_id)
    if not session or session.tenant_id != context.tenant_id or session.user_id != context.user_id:
        raise HTTPException(status_code=404, detail="Attempt not found")
    return session.order_test(payload.test_id)


@app.post("/v1/attempts/{attempt_id}/assessment")
def submit_assessment(
    attempt_id: str,
    payload: AssessmentRequest,
    context: AuthContext = Depends(get_auth_context),
) -> dict:
    database_url = os.getenv("DATABASE_URL")
    if database_url and attempt_id not in sessions:
        if not payload.diagnosis.strip():
            raise HTTPException(status_code=422, detail="Enter a working diagnosis before submitting.")
        with Session(_engine(database_url)) as database:
            attempt = find_attempt(database, attempt_id=attempt_id, tenant_id=context.tenant_id, user_id=context.user_id)
            case = published_case(database, context.tenant_id, str(attempt.case_id))
            return persist_assessment(database, attempt=attempt, case=case, diagnosis=payload.diagnosis.strip(), plan=payload.plan.strip())
    session = sessions.get(attempt_id)
    if not session or session.tenant_id != context.tenant_id or session.user_id != context.user_id:
        raise HTTPException(status_code=404, detail="Attempt not found")
    if not payload.diagnosis.strip():
        raise HTTPException(status_code=422, detail="Enter a working diagnosis before submitting.")
    return session.submit_assessment(payload.diagnosis.strip(), payload.plan.strip())


@app.post("/v1/attempts/{attempt_id}/complete")
def complete_attempt(
    attempt_id: str,
    context: AuthContext = Depends(get_auth_context),
) -> dict:
    database_url = os.getenv("DATABASE_URL")
    if database_url and attempt_id not in sessions:
        with Session(_engine(database_url)) as database:
            attempt = find_attempt(
                database,
                attempt_id=attempt_id,
                tenant_id=context.tenant_id,
                user_id=context.user_id,
            )
            case = published_case(database, context.tenant_id, str(attempt.case_id))
            session = session_from_attempt(database, attempt, case)
            if attempt.status == "in_progress":
                attempt.status = "completed"
                attempt.score = session.score
                attempt.completed_at = datetime.now(timezone.utc)
                database.add(
                    AttemptEvent(
                        tenant_id=attempt.tenant_id,
                        attempt_id=attempt.id,
                        sequence_number=next_sequence_number(database, attempt),
                        idempotency_key=f"complete:{attempt.id}",
                        event_type="attempt_completed",
                        payload={"score": session.score},
                    )
                )
                database.commit()
            return session.complete()

    session = sessions.get(attempt_id)
    if (
        not session
        or session.tenant_id != context.tenant_id
        or session.user_id != context.user_id
    ):
        raise HTTPException(status_code=404, detail="Attempt not found")
    return session.complete()
