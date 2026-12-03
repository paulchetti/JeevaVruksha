from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import Attempt, AttemptEvent, ClinicalCase
from .simulation import Action, CaseDefinition, CaseSession


def case_definition(case: ClinicalCase) -> CaseDefinition:
    """Convert a reviewed case record into the deterministic runtime format."""
    content = case.content
    vitals = content.get("initial_vitals") if isinstance(content, dict) else None
    actions = content.get("actions") if isinstance(content, dict) else None
    if not isinstance(vitals, dict) or not isinstance(actions, dict):
        raise HTTPException(
            status_code=409,
            detail="This published case has invalid simulation content.",
        )
    for action_id, action in actions.items():
        if (
            not isinstance(action_id, str)
            or not isinstance(action, dict)
            or not isinstance(action.get("label"), str)
            or not isinstance(action.get("points"), (int, float))
        ):
            raise HTTPException(
                status_code=409,
                detail="This published case has invalid simulation content.",
            )
        prerequisite = action.get("requires")
        if prerequisite is not None and (
            not isinstance(prerequisite, str) or prerequisite not in actions
        ):
            raise HTTPException(
                status_code=409,
                detail="This published case has invalid simulation content.",
            )
    optional_dicts = ("patient", "dialogue", "tests", "assessment_feedback")
    optional_lists = ("treatment_options",)
    for key in optional_dicts:
        if key in content and not isinstance(content[key], dict):
            raise HTTPException(status_code=409, detail="This published case has invalid simulation content.")
    for key in optional_lists:
        if key in content and not isinstance(content[key], list):
            raise HTTPException(status_code=409, detail="This published case has invalid simulation content.")
    tests = content.get("tests", {})
    if any(not isinstance(test_id, str) or not isinstance(value, dict) for test_id, value in tests.items()):
        raise HTTPException(status_code=409, detail="This published case has invalid simulation content.")
    return CaseDefinition(
        id=str(case.id),
        title=case.title,
        specialty=case.specialty,
        duration_minutes=case.duration_minutes,
        initial_vitals={str(name): str(value) for name, value in vitals.items()},
        actions=actions,
        patient={str(name): str(value) for name, value in content.get("patient", {}).items()},
        dialogue={str(name): str(value) for name, value in content.get("dialogue", {}).items()},
        tests={str(name): {str(field): str(value) for field, value in test.items()} for name, test in tests.items()},
        treatment_options=[str(option) for option in content.get("treatment_options", [])],
        difficulty=str(content.get("difficulty", "Intermediate")),
        setting=str(content.get("setting", "Outpatient clinic")),
        assessment_feedback={str(name): str(value) for name, value in content.get("assessment_feedback", {}).items()},
    )


def published_case(database: Session, tenant_id: str, case_id: str) -> ClinicalCase:
    case = database.scalar(
        select(ClinicalCase).where(
            ClinicalCase.id == case_id,
            ClinicalCase.tenant_id == tenant_id,
            ClinicalCase.status == "published",
            ClinicalCase.review_status == "approved",
        )
    )
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    return case


def session_from_attempt(
    database: Session, attempt: Attempt, case: ClinicalCase
) -> CaseSession:
    runtime_case = case_definition(case)
    session = CaseSession(
        id=str(attempt.id),
        tenant_id=str(attempt.tenant_id),
        user_id=str(attempt.user_id),
        case=runtime_case,
        started_at=attempt.started_at,
        status=attempt.status,
    )
    opening = runtime_case.patient.get("opening")
    if opening:
        session.conversation.append({"speaker": "patient", "text": opening, "at": attempt.started_at.isoformat()})
    events = database.scalars(
        select(AttemptEvent)
        .where(
            AttemptEvent.tenant_id == attempt.tenant_id,
            AttemptEvent.attempt_id == attempt.id,
        )
        .order_by(AttemptEvent.sequence_number)
    )
    for event in events:
        if event.event_type == "action_recorded":
            action_id = event.payload.get("action_id")
            if not isinstance(action_id, str):
                continue
            session.apply(Action(action_id=action_id, reasoning=event.payload.get("reasoning")))
            if session.events:
                session.events[-1]["at"] = event.occurred_at.isoformat()
        elif event.event_type == "conversation_recorded":
            question = event.payload.get("question")
            answer = event.payload.get("answer")
            if isinstance(question, str) and isinstance(answer, str):
                at = event.occurred_at.isoformat()
                session.conversation.extend([
                    {"speaker": "student", "text": question, "at": at},
                    {"speaker": "patient", "text": answer, "at": at},
                ])
        elif event.event_type == "test_ordered":
            test_id = event.payload.get("test_id")
            if isinstance(test_id, str) and test_id in runtime_case.tests and test_id not in session.ordered_tests:
                session.ordered_tests.append(test_id)
        elif event.event_type == "assessment_submitted":
            feedback = event.payload.get("feedback")
            if isinstance(feedback, str):
                session.assessment_feedback = feedback
    return session


def next_sequence_number(database: Session, attempt: Attempt) -> int:
    latest = database.scalar(
        select(func.max(AttemptEvent.sequence_number)).where(
            AttemptEvent.tenant_id == attempt.tenant_id,
            AttemptEvent.attempt_id == attempt.id,
        )
    )
    return (latest or 0) + 1


def find_attempt(
    database: Session, *, attempt_id: str, tenant_id: str, user_id: str
) -> Attempt:
    attempt = database.scalar(
        select(Attempt)
        .where(
            Attempt.id == attempt_id,
            Attempt.tenant_id == tenant_id,
            Attempt.user_id == user_id,
        )
        .with_for_update()
    )
    if attempt is None:
        raise HTTPException(status_code=404, detail="Attempt not found")
    return attempt


def record_action(
    database: Session,
    *,
    attempt: Attempt,
    case: ClinicalCase,
    action: Action,
    idempotency_key: str,
) -> dict:
    if attempt.status != "in_progress":
        raise HTTPException(status_code=409, detail="This attempt has already been completed.")
    existing = database.scalar(
        select(AttemptEvent).where(
            AttemptEvent.tenant_id == attempt.tenant_id,
            AttemptEvent.attempt_id == attempt.id,
            AttemptEvent.idempotency_key == idempotency_key,
        )
    )
    session = session_from_attempt(database, attempt, case)
    if existing is not None:
        response = session.public_state()
        response["message"] = existing.payload.get("message", "Action already recorded.")
        return response

    completed_count = len(session.completed_actions)
    response = session.apply(action)
    was_recorded = len(session.completed_actions) > completed_count
    database.add(
        AttemptEvent(
            tenant_id=attempt.tenant_id,
            attempt_id=attempt.id,
            sequence_number=next_sequence_number(database, attempt),
            idempotency_key=idempotency_key,
            event_type="action_recorded" if was_recorded else "action_rejected",
            payload={
                "action_id": action.action_id,
                "reasoning": action.reasoning,
                "message": response["message"],
            },
        )
    )
    attempt.score = session.score
    database.commit()
    return response


def persist_message(database: Session, *, attempt: Attempt, case: ClinicalCase, message: str) -> dict:
    if attempt.status != "in_progress":
        raise HTTPException(status_code=409, detail="This attempt has already been completed.")
    session = session_from_attempt(database, attempt, case)
    response = session.respond(message)
    answer = session.conversation[-1]["text"]
    database.add(AttemptEvent(
        tenant_id=attempt.tenant_id, attempt_id=attempt.id,
        sequence_number=next_sequence_number(database, attempt),
        idempotency_key=f"message:{attempt.id}:{next_sequence_number(database, attempt)}",
        event_type="conversation_recorded", payload={"question": message, "answer": answer},
    ))
    database.commit()
    return response


def persist_test_order(database: Session, *, attempt: Attempt, case: ClinicalCase, test_id: str) -> dict:
    if attempt.status != "in_progress":
        raise HTTPException(status_code=409, detail="This attempt has already been completed.")
    session = session_from_attempt(database, attempt, case)
    response = session.order_test(test_id)
    if test_id in case_definition(case).tests and test_id not in [
        event.payload.get("test_id") for event in database.scalars(select(AttemptEvent).where(AttemptEvent.tenant_id == attempt.tenant_id, AttemptEvent.attempt_id == attempt.id, AttemptEvent.event_type == "test_ordered"))
    ]:
        sequence = next_sequence_number(database, attempt)
        database.add(AttemptEvent(tenant_id=attempt.tenant_id, attempt_id=attempt.id, sequence_number=sequence, idempotency_key=f"test:{attempt.id}:{test_id}", event_type="test_ordered", payload={"test_id": test_id}))
        database.commit()
    return response


def persist_assessment(database: Session, *, attempt: Attempt, case: ClinicalCase, diagnosis: str, plan: str) -> dict:
    if attempt.status != "in_progress":
        raise HTTPException(status_code=409, detail="This attempt has already been completed.")
    session = session_from_attempt(database, attempt, case)
    response = session.submit_assessment(diagnosis, plan)
    sequence = next_sequence_number(database, attempt)
    database.add(AttemptEvent(tenant_id=attempt.tenant_id, attempt_id=attempt.id, sequence_number=sequence, idempotency_key=f"assessment:{attempt.id}:{sequence}", event_type="assessment_submitted", payload={"diagnosis": diagnosis, "plan": plan, "feedback": session.assessment_feedback}))
    database.commit()
    return response
