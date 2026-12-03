import os
import unittest
from unittest.mock import patch

from sqlalchemy.orm import Session

from app.admin import (
    ClinicalCaseCreate,
    ProtocolPackCreate,
    create_case,
    create_protocol_pack,
    publish_case,
    publish_protocol_pack,
    submit_case_for_review,
    submit_protocol_pack_for_review,
)
from app.auth import AuthContext, _engine
from app.models import Base, Membership, Tenant, User


class ContentAdministrationTests(unittest.TestCase):
    database_url = "sqlite://"
    tenant_id = "00000000-0000-0000-0000-000000000301"
    reviewer_id = "00000000-0000-0000-0000-000000000302"

    def setUp(self) -> None:
        _engine.cache_clear()
        self.engine = _engine(self.database_url)
        Base.metadata.create_all(self.engine)
        with Session(self.engine) as database:
            database.add_all(
                [
                    Tenant(id=self.tenant_id, slug="content-college", name="College"),
                    User(
                        id=self.reviewer_id,
                        oidc_issuer="https://issuer.example",
                        oidc_subject="reviewer-1",
                    ),
                ]
            )
            database.flush()
            database.add(
                Membership(
                    tenant_id=self.tenant_id,
                    user_id=self.reviewer_id,
                    role="clinical_content_reviewer",
                )
            )
            database.commit()
        self.environment = patch.dict(os.environ, {"DATABASE_URL": self.database_url})
        self.environment.start()
        self.context = AuthContext(
            tenant_id=self.tenant_id,
            user_id=self.reviewer_id,
            role="clinical_content_reviewer",
        )

    def tearDown(self) -> None:
        self.environment.stop()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()
        _engine.cache_clear()

    def test_reviewed_protocol_and_case_can_be_published(self) -> None:
        pack = create_protocol_pack(
            ProtocolPackCreate(version="v1", title="ACLS local protocol"), self.context
        )
        submit_protocol_pack_for_review(pack["id"], self.context)
        published_pack = publish_protocol_pack(pack["id"], self.context)
        case = create_case(
            ClinicalCaseCreate(
                protocol_pack_id=pack["id"],
                slug="cardiac-arrest",
                case_version="v1",
                title="Adult cardiac arrest",
                specialty="Emergency medicine",
                duration_minutes=12,
                content={
                    "initial_vitals": {"HR": "0"},
                    "actions": {"start-cpr": {"label": "Start CPR", "points": 30}},
                },
            ),
            self.context,
        )
        submit_case_for_review(case["id"], self.context)
        published_case = publish_case(case["id"], self.context)

        self.assertEqual(published_pack["status"], "published")
        self.assertEqual(published_case["status"], "published")


if __name__ == "__main__":
    unittest.main()
