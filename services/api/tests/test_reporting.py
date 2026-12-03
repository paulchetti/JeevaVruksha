import os
import unittest
from datetime import date, datetime, timezone
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.auth import AuthContext, _engine
from app.models import Attempt, Base, ClinicalCase, Membership, ProtocolPack, Tenant, User
from app.reporting import case_report, list_my_attempts, tenant_summary


class ReportingTests(unittest.TestCase):
    database_url = "sqlite://"
    tenant_id = "00000000-0000-0000-0000-000000000401"
    faculty_id = "00000000-0000-0000-0000-000000000402"
    learner_id = "00000000-0000-0000-0000-000000000403"
    pack_id = "00000000-0000-0000-0000-000000000404"
    case_id = "00000000-0000-0000-0000-000000000405"

    def setUp(self) -> None:
        _engine.cache_clear()
        self.engine = _engine(self.database_url)
        Base.metadata.create_all(self.engine)
        with Session(self.engine) as database:
            database.add_all(
                [
                    Tenant(id=self.tenant_id, slug="reports-college", name="College"),
                    User(id=self.faculty_id, oidc_issuer="issuer", oidc_subject="faculty"),
                    User(id=self.learner_id, oidc_issuer="issuer", oidc_subject="learner"),
                ]
            )
            database.flush()
            database.add_all(
                [
                    Membership(tenant_id=self.tenant_id, user_id=self.faculty_id, role="faculty"),
                    Membership(tenant_id=self.tenant_id, user_id=self.learner_id, role="student"),
                    ProtocolPack(
                        id=self.pack_id,
                        tenant_id=self.tenant_id,
                        version="v1",
                        title="Protocol",
                        status="published",
                        review_status="approved",
                        effective_date=date.today(),
                        reviewed_by_user_id=self.faculty_id,
                    ),
                ]
            )
            database.flush()
            database.add(
                ClinicalCase(
                    id=self.case_id,
                    tenant_id=self.tenant_id,
                    protocol_pack_id=self.pack_id,
                    slug="report-case",
                    case_version="v1",
                    protocol_pack_version="v1",
                    title="Report case",
                    specialty="Emergency medicine",
                    duration_minutes=10,
                    status="published",
                    review_status="approved",
                    effective_date=date.today(),
                    reviewed_by_user_id=self.faculty_id,
                )
            )
            database.flush()
            database.add_all(
                [
                    Attempt(
                        tenant_id=self.tenant_id,
                        user_id=self.learner_id,
                        case_id=self.case_id,
                        case_version="v1",
                        protocol_pack_version="v1",
                        idempotency_key="report-attempt-1",
                        status="completed",
                        score=75,
                        completed_at=datetime.now(timezone.utc),
                    ),
                    Attempt(
                        tenant_id=self.tenant_id,
                        user_id=self.learner_id,
                        case_id=self.case_id,
                        case_version="v1",
                        protocol_pack_version="v1",
                        idempotency_key="report-attempt-2",
                        status="in_progress",
                    ),
                ]
            )
            database.commit()
        self.environment = patch.dict(os.environ, {"DATABASE_URL": self.database_url})
        self.environment.start()

    def tearDown(self) -> None:
        self.environment.stop()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()
        _engine.cache_clear()

    def test_learner_history_contains_only_own_attempts(self) -> None:
        response = list_my_attempts(
            context=AuthContext(self.tenant_id, self.learner_id, "student")
        )
        self.assertEqual(len(response["attempts"]), 2)
        self.assertEqual(response["attempts"][0]["case"]["title"], "Report case")

    def test_faculty_summary_and_case_report_are_tenant_scoped(self) -> None:
        context = AuthContext(self.tenant_id, self.faculty_id, "faculty")
        summary = tenant_summary(context=context)
        cases = case_report(context=context)

        self.assertEqual(summary["attempts_total"], 2)
        self.assertEqual(summary["attempts_completed"], 1)
        self.assertEqual(summary["average_completed_score"], 75.0)
        self.assertEqual(cases[0]["attempts_total"], 2)

    def test_students_cannot_access_tenant_reports(self) -> None:
        with self.assertRaises(HTTPException) as error:
            tenant_summary(
                context=AuthContext(self.tenant_id, self.learner_id, "student")
            )
        self.assertEqual(error.exception.status_code, 403)


if __name__ == "__main__":
    unittest.main()
