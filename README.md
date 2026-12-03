# DaignoSim

DaignoSim is an institution-only virtual clinical patient simulator for MBBS emergency training. It combines dynamic patient vitals, emergency decision tracking, protocol-traceable scoring, and a future constrained Gemini integration for learning feedback.

## Included

- `apps/web`: Next.js PWA learner shell with an interactive adult cardiac-arrest simulation.
- `services/api`: FastAPI service with tenant-aware request context and a deterministic simulation engine.
- `infra`: local PostgreSQL and production Docker Compose configuration.

## Run locally

1. Optionally start PostgreSQL: `docker compose -f infra/docker-compose.yml up -d`.
2. In `services/api`, create a virtual environment, install `requirements.txt`, copy `.env.example` to `.env`, then run `uvicorn app.main:app --reload --port 8000`.
3. In `apps/web`, copy `.env.example` to `.env.local`, install packages with `npm install`, then run `npm run dev`.

Open `http://localhost:3000`. The public landing page describes the platform and directs each person to the role-based login page. Local development can use college credentials; institutional OIDC sign-in is also available after configuration.

## College role-based access

The application has three workspaces:

- **Student**: uses a college ID or roll number to practise assigned cases and review learning activity.
- **Faculty**: uses a staff ID to view learner progress and prepare clinically reviewed simulation material.
- **Administration**: uses a staff ID to manage student and staff access records.

For local development, set `COLLEGE_LOCAL_AUTH_ENABLED=true`, a strong `NEXTAUTH_SECRET`, and `NEXT_PUBLIC_COLLEGE_SLUG` in `apps/web/.env.local`. Set a separate strong `LOCAL_AUTH_SECRET` and `DATABASE_URL` in `services/api/.env`, run `alembic upgrade head`, then create accounts through the administration API or dashboard. Credentials and personal information must never be committed to the repository.

The local credential provider is intended for a controlled college deployment. In production, use HTTPS, a production-grade PostgreSQL database, a unique high-entropy `LOCAL_AUTH_SECRET`, and a secure account-recovery/password-change process, or configure the supported institutional OIDC provider.

The local demo sends `NEXT_PUBLIC_DEMO_TENANT_ID` as an `X-Tenant-ID` header. It is only a development stub, is visible to browser users, and is not authentication or a tenant-security boundary. Without `DATABASE_URL`, attempts are stored in API process memory and are lost when the API restarts. Do not deploy this demo configuration as a multi-college service.

Run the API and deterministic simulation tests from `services/api` with `python -m unittest discover -s tests`.
In `apps/web`, run `npm run lint`, `npm run format:check`, and `npm run typecheck` to validate the frontend.

The API database schema is versioned with Alembic. Set `DATABASE_URL` in `services/api/.env` to a PostgreSQL connection string before running `alembic upgrade head` from `services/api`. When a database is configured, the API reads only published, locally approved cases and persists attempts plus action events. Attempt access is scoped to the authenticated user and tenant.

Database-backed cases need a `content` JSON object containing `initial_vitals` and `actions`. Each action must have a learner-visible `label` and numeric `points`; optional `critical`, `requires`, and `unsafe` fields use the same deterministic rules as the demo case. Faculty and reviewers can manage packs and cases through the `/admin` web page, while institutional administrators can use the tenant-scoped `/v1/admin` APIs for memberships and invitations. Learners have attempt history at `/v1/me/attempts`; faculty reports are available through `/v1/reports`.

Institutional sign-in uses a configurable OIDC provider. The web server keeps the provider access token in its encrypted, HTTP-only NextAuth session and proxies API requests server-side; the browser never receives that token. Configure the OIDC issuer/client credentials and `NEXTAUTH_SECRET` in the web server environment. Configure `AUTH_MODE=oidc`, `APP_ENV=production`, the matching `OIDC_ISSUER`, `OIDC_AUDIENCE`, `OIDC_JWKS_URL`, and `DATABASE_URL` in the API environment. The API accepts signed RS256 JWT access tokens only, and rejects identities without an enrolled membership and active institution subscription. College administrators can issue one-time invitations, which recipients accept after institutional sign-in.

## Production deployment

The repository includes production container images, Docker Compose orchestration, and GitHub Actions CI. The production stack runs PostgreSQL privately, applies Alembic migrations before the API starts, and exposes the web application only on `127.0.0.1` for a TLS reverse proxy.

1. Provision a Linux host with Docker Engine and Docker Compose plugin. Put it behind an HTTPS reverse proxy (for example, Nginx, Caddy, or your institution's ingress) at a single public hostname.
2. Configure an OIDC client with the callback URL `https://<hostname>/api/auth/callback/institution` and an API audience matching `OIDC_AUDIENCE`.
3. Copy `infra/.env.production.example` to `infra/.env.production`; set every secret and replace the example hostname. Generate `NEXTAUTH_SECRET` with `openssl rand -base64 32`. Use a URL-safe database password, or percent-encode it for the connection URL.
4. Build and start the stack:

   ```sh
   docker compose --env-file infra/.env.production -f infra/docker-compose.production.yml up -d --build
   ```

5. Configure the reverse proxy to terminate TLS and forward the public hostname to `http://127.0.0.1:3000`. Do not publish port 5432 or port 8000 to the internet.
6. Confirm `docker compose --env-file infra/.env.production -f infra/docker-compose.production.yml ps` reports healthy API and web containers. Keep encrypted PostgreSQL backups and test restoring them before onboarding learners.
7. Bootstrap the first institution and administrator using the OIDC issuer and subject for that person. Run this only once per institution:

   ```sh
   docker compose --env-file infra/.env.production -f infra/docker-compose.production.yml exec api python scripts/bootstrap_institution.py --tenant-slug <college-slug> --tenant-name "<College name>" --issuer "$OIDC_ISSUER" --subject "<OIDC subject>" --email "admin@college.edu" --display-name "Initial administrator"
   ```

   The new administrator can sign in, invite colleagues, and use `/admin` to publish clinically approved protocol packs and cases.

Before learner onboarding, have a qualified clinical reviewer approve and publish at least one protocol pack and case. The application intentionally denies access without an active membership, active subscription, and published content.

CI runs API tests plus frontend lint, formatting, type, build, and container-build checks for pull requests and pushes to `main`.

## Safety boundary

DaignoSim is for education and simulation only. Not for real patient care.
