"""Create the first tenant administrator and active subscription.

Run after `alembic upgrade head`, with DATABASE_URL set. This command is intended
for controlled institutional provisioning, not as a public web endpoint.
"""

import argparse
import os
from datetime import datetime, timezone

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.models import Membership, Subscription, Tenant, User


def main() -> None:
    parser = argparse.ArgumentParser(description="Bootstrap a DaignoSim institution")
    parser.add_argument("--tenant-slug", required=True)
    parser.add_argument("--tenant-name", required=True)
    parser.add_argument("--issuer", required=True)
    parser.add_argument("--subject", required=True)
    parser.add_argument("--email", required=True)
    parser.add_argument("--display-name", default=None)
    parser.add_argument("--plan-code", default="institution")
    arguments = parser.parse_args()

    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        parser.error("DATABASE_URL must be set")
    engine = create_engine(database_url, pool_pre_ping=True)
    with Session(engine) as database:
        if database.scalar(select(Tenant.id).where(Tenant.slug == arguments.tenant_slug)):
            parser.error("A tenant with this slug already exists")
        if database.scalar(
            select(User.id).where(
                User.oidc_issuer == arguments.issuer,
                User.oidc_subject == arguments.subject,
            )
        ):
            parser.error("This OIDC identity is already enrolled")
        tenant = Tenant(slug=arguments.tenant_slug, name=arguments.tenant_name)
        user = User(
            oidc_issuer=arguments.issuer,
            oidc_subject=arguments.subject,
            email=arguments.email.lower(),
            display_name=arguments.display_name,
        )
        database.add_all([tenant, user])
        database.flush()
        database.add_all(
            [
                Membership(tenant_id=tenant.id, user_id=user.id, role="college_admin"),
                Subscription(
                    tenant_id=tenant.id,
                    plan_code=arguments.plan_code,
                    status="active",
                    starts_at=datetime.now(timezone.utc),
                ),
            ]
        )
        database.commit()
        print(f"Bootstrapped {tenant.name} ({tenant.id}); administrator user: {user.id}")


if __name__ == "__main__":
    main()
