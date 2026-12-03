import os
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.auth import AuthContext, _engine
from app.models import Base, Membership, Tenant, User
from app.onboarding import (
    InvitationAccept,
    InvitationCreate,
    accept_invitation,
    create_invitation,
    list_members,
    revoke_invitation,
    MembershipUpdate,
    update_member,
)


class OnboardingTests(unittest.TestCase):
    database_url = "sqlite://"
    tenant_id = "00000000-0000-0000-0000-000000000401"
    admin_id = "00000000-0000-0000-0000-000000000402"

    def setUp(self) -> None:
        _engine.cache_clear()
        self.engine = _engine(self.database_url)
        Base.metadata.create_all(self.engine)
        with Session(self.engine) as database:
            database.add_all(
                [
                    Tenant(id=self.tenant_id, slug="onboarding-college", name="College"),
                    User(
                        id=self.admin_id,
                        oidc_issuer="https://issuer.example",
                        oidc_subject="admin-1",
                        email="admin@example.edu",
                    ),
                ]
            )
            database.flush()
            database.add(
                Membership(
                    tenant_id=self.tenant_id,
                    user_id=self.admin_id,
                    role="college_admin",
                )
            )
            database.commit()
        self.environment = patch.dict(os.environ, {"DATABASE_URL": self.database_url})
        self.environment.start()
        self.context = AuthContext(
            tenant_id=self.tenant_id, user_id=self.admin_id, role="college_admin"
        )

    def tearDown(self) -> None:
        self.environment.stop()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()
        _engine.cache_clear()

    def test_invited_oidc_user_is_enrolled_once(self) -> None:
        invitation = create_invitation(
            InvitationCreate(email="student@example.edu", role="student"), self.context
        )
        claims = {
            "iss": "https://issuer.example",
            "sub": "student-1",
            "email": "student@example.edu",
            "name": "Student One",
        }
        with patch("app.onboarding._invitation_claims", return_value=claims):
            accepted = accept_invitation(InvitationAccept(token=invitation["token"]))

        self.assertEqual(accepted["tenant_id"], self.tenant_id)
        self.assertEqual(accepted["role"], "student")
        members = list_members(self.context)
        self.assertEqual(len(members), 2)

    def test_pending_invitation_can_be_revoked(self) -> None:
        invitation = create_invitation(
            InvitationCreate(email="revoke@example.edu", role="faculty"), self.context
        )
        self.assertIsNone(revoke_invitation(invitation["id"], self.context))

    def test_final_college_admin_cannot_be_demoted(self) -> None:
        with self.assertRaises(HTTPException) as error:
            update_member(
                self.admin_id,
                MembershipUpdate(role="faculty"),
                self.context,
            )

        self.assertEqual(error.exception.status_code, 409)


if __name__ == "__main__":
    unittest.main()
