# ICT Guardian

## Sprint 1 local development

Prerequisites:

- Docker Desktop with the Linux/WSL2 engine running
- Node.js 22+
- Python 3.12+

Start services:

```powershell
npm install
npm ci --prefix apps/web
python -m venv .venv
.\\.venv\\Scripts\\python.exe -m pip install -r apps/api/requirements.txt
npx supabase start
npx supabase db reset
Copy-Item apps/web/.env.example apps/web/.env.local
```

Set `NEXT_PUBLIC_SUPABASE_ANON_KEY` in `apps/web/.env.local` from `npx supabase status`.

Start the applications:

```powershell
npm run dev
.\\.venv\\Scripts\\python.exe -m uvicorn app.main:app --app-dir apps/api --port 8000
```

Local endpoints:

- Web: `http://localhost:3000`
- API: `http://127.0.0.1:8000`
- Supabase Studio: `http://127.0.0.1:15423`

Migration and rollback:

```powershell
npx supabase db reset
npx supabase db diff -f rollback_sprint1
npx supabase stop
```

Rollback must be reviewed and executed only after preserving any pilot data. The Sprint 1 migration creates organisation, membership and audit tables and revokes ordinary write access.

## Sprint 2 organisation and device management

Apply the Sprint 2 migration with `npx supabase db reset`.

Sprint 2 provides organisation timezone settings, organisation-scoped membership management for existing Supabase users, and device registration/archive workflows. Invitation delivery is not enabled because provider and invitation rules remain unapproved.

Organisation owners and admins can manage settings, memberships and devices. Operators and viewers can read organisation data but cannot perform mutations. Device identities are unique within an organisation by hostname, serial number or asset tag.

## Sprint 3-8 MVP implementation

The extended MVP migration adds persisted availability checks, agent enrolments, telemetry, alerts,
notification records, tickets and comments.

API groups:

- `/api/organisations/{organisation_id}/dashboard`
- `/api/organisations/{organisation_id}/devices/{device_id}/check`
- `/api/organisations/{organisation_id}/agents/*`
- `/api/organisations/{organisation_id}/alerts/*`
- `/api/organisations/{organisation_id}/tickets/*`
- `/api/organisations/{organisation_id}/audit`

Agent credentials are generated once and only a SHA-256 credential hash is persisted. The agent
credential header is `X-Agent-Credential`. Heartbeats and telemetry require a valid, unrevoked
credential. The API bounds telemetry payloads and applies a basic per-client request limit.
