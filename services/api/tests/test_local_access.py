import os
import unittest
from unittest.mock import patch

from sqlalchemy.orm import Session

from app.auth import AuthContext, _engine, get_auth_context
from app.local_access import (
    LoginInput,
    PersonInput,
    create_person,
    hash_password,
    local_login,
)
from app.models import Base, CollegeCredential, Membership, Tenant, User


class LocalAccessTests(unittest.TestCase):
    url = "sqlite://"
    tenant_id = "00000000-0000-0000-0000-000000000801"
    admin_id = "00000000-0000-0000-0000-000000000802"

    def setUp(self):
        _engine.cache_clear(); self.engine = _engine(self.url); Base.metadata.create_all(self.engine)
        with Session(self.engine) as db:
            db.add(Tenant(id=self.tenant_id, slug="demo-college", name="Demo College"))
            db.add(User(id=self.admin_id, oidc_issuer="local", oidc_subject="admin", display_name="Administrator")); db.flush()
            db.add(Membership(tenant_id=self.tenant_id, user_id=self.admin_id, role="college_admin"))
            db.add(CollegeCredential(tenant_id=self.tenant_id, user_id=self.admin_id, username="ADMIN001", password_hash=hash_password("TemporaryPass123")))
            db.commit()
        self.env = patch.dict(os.environ, {"DATABASE_URL": self.url, "LOCAL_AUTH_SECRET": "test-local-secret-with-at-least-32-characters"}); self.env.start()

    def tearDown(self):
        self.env.stop(); Base.metadata.drop_all(self.engine); self.engine.dispose(); _engine.cache_clear()

    def test_admin_creates_and_student_signs_in_with_college_id(self):
        context = AuthContext(self.tenant_id, self.admin_id, "college_admin")
        person = create_person(PersonInput(name="Asha Rao", roll_number="MBBS2401", temporary_password="FirstLogin123", role="student", class_name="MBBS Year 2", city="Hyderabad"), context=context)
        self.assertEqual(person["roll_number"], "MBBS2401")
        logged_in = local_login(LoginInput(tenant_slug="demo-college", username="MBBS2401", password="FirstLogin123"))
        self.assertEqual(logged_in["user"]["name"], "Asha Rao")
        self.assertEqual(logged_in["user"]["role"], "student")
        context_from_token = get_auth_context(x_local_session=logged_in["access_token"])
        self.assertEqual(context_from_token.user_id, person["id"])


if __name__ == "__main__":
    unittest.main()
