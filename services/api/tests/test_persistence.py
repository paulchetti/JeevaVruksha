import os
import unittest
from datetime import date
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.auth import AuthContext, _engine
from app.main import (
    ActionRequest,
    AssessmentRequest,
    ConversationRequest,
    TestOrderRequest,
    complete_attempt,
    message_patient,
    order_test,
    record_action,
    start_attempt,
    submit_assessment,
)
from app.models import Base, ClinicalCase, Membership, ProtocolPack, Tenant, User


class PersistentAttemptTests(unittest.TestCase):
    database_url = "sqlite://"
    tenant_id = "00000000-0000-0000-0000-000000000201"
    user_id = "00000000-0000-0000-0000-000000000202"
    pack_id = "00000000-0000-0000-0000-000000000203"
    case_id = "00000000-0000-0000-0000-000000000204"

    def setUp(self) -> None:
        _engine.cache_clear()
        self.engine = _engine(self.database_url)

        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(connection, _record) -> None:
            connection.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(self.engine)
        with Session(self.engine) as database:
            database.add_all(
                [
                    Tenant(id=self.tenant_id, slug="persistence-college", name="College"),
                    User(
                        id=self.user_id,
                        oidc_issuer="https://issuer.example",
                        oidc_subject="learner-1",
                    ),
                ]
            )
            database.flush()
            database.add(
                Membership(
                    tenant_id=self.tenant_id, user_id=self.user_id, role="student"
                )
            )
            database.add(
                ProtocolPack(
                    id=self.pack_id,
                    tenant_id=self.tenant_id,
                    version="v1",
                    title="Test protocol",
                    status="published",
                    review_status="approved",
                    effective_date=date.today(),
                    reviewed_by_user_id=self.user_id,
                )
            )
            database.flush()
            database.add(
                ClinicalCase(
                    id=self.case_id,
                    tenant_id=self.tenant_id,
                    protocol_pack_id=self.pack_id,
                    slug="test-case",
                    case_version="v1",
                    protocol_pack_version="v1",
                    title="Persistent test case",
                    specialty="Emergency medicine",
                    duration_minutes=10,
                    status="published",
                    review_status="approved",
                    effective_date=date.today(),
                    reviewed_by_user_id=self.user_id,
                    content={
                        "initial_vitals": {"HR": "0"},
                        "patient": {"name": "Test patient", "opening": "I feel unwell."},
                        "dialogue": {"pain": "The pain started this morning."},
                        "tests": {"bloods": {"label": "Blood tests", "result": "Normal", "interpretation": "No acute abnormality."}},
                        "assessment_feedback": {"test": "Assessment aligns with the simulated case."},
                        "actions": {
                            "start-cpr": {
                                "label": "Start CPR",
                                "points": 30,
                                "critical": True,
                            }
                        },
                    },
                )
            )
            database.commit()
        self.environment = patch.dict(os.environ, {"DATABASE_URL": self.database_url})
        self.environment.start()

    def tearDown(self) -> None:
        self.environment.stop()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()
        _engine.cache_clear()

    def test_attempt_and_actions_are_persisted_and_rehydrated(self) -> None:
        context = AuthContext(
            tenant_id=self.tenant_id, user_id=self.user_id, role="student"
        )
        attempt = start_attempt(
            self.case_id, context=context, idempotency_key="attempt-request-1"
        )
        updated = record_action(
            attempt["attempt_id"],
            ActionRequest(action_id="start-cpr", idempotency_key="action-request-1"),
            context=context,
        )
        replayed = record_action(
            attempt["attempt_id"],
            ActionRequest(action_id="start-cpr", idempotency_key="action-request-1"),
            context=context,
        )

        self.assertEqual(updated["score"], 30)
        self.assertEqual(replayed["score"], 30)
        self.assertEqual(replayed["completed_actions"], ["start-cpr"])
        self.assertEqual(len(replayed["timeline"]), 1)

        completed = complete_attempt(attempt["attempt_id"], context=context)
        self.assertEqual(completed["status"], "completed")

        with self.assertRaises(HTTPException) as error:
            record_action(
                attempt["attempt_id"],
                ActionRequest(action_id="start-cpr", idempotency_key="action-request-2"),
                context=context,
            )
        self.assertEqual(error.exception.status_code, 409)

    def test_conversation_orders_and_assessment_are_persisted(self) -> None:
        context = AuthContext(tenant_id=self.tenant_id, user_id=self.user_id, role="student")
        attempt = start_attempt(self.case_id, context=context, idempotency_key="attempt-request-2")
        replied = message_patient(attempt["attempt_id"], ConversationRequest(message="Tell me about your pain"), context=context)
        ordered = order_test(attempt["attempt_id"], TestOrderRequest(test_id="bloods"), context=context)
        assessed = submit_assessment(attempt["attempt_id"], AssessmentRequest(diagnosis="Test diagnosis", plan="Observe"), context=context)
        self.assertEqual(replied["conversation"][-1]["text"], "The pain started this morning.")
        self.assertTrue(ordered["tests"][0]["ordered"])
        self.assertEqual(assessed["assessment_feedback"], "Assessment aligns with the simulated case.")

        replayed = record_action(
            attempt["attempt_id"], ActionRequest(action_id="start-cpr", idempotency_key="action-request-3"), context=context
        )
        self.assertEqual(len(replayed["conversation"]), 3)
        self.assertTrue(replayed["tests"][0]["ordered"])
        self.assertEqual(replayed["assessment_feedback"], "Assessment aligns with the simulated case.")


if __name__ == "__main__":
    unittest.main()
