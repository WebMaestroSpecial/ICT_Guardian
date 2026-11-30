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
