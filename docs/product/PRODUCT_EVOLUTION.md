# Abidem ICT Guardian - Product Evolution Document

This document records material product, architecture, scope and implementation decisions chronologically. It is append-only.

## 2026-11-29 - Architecture and Sprint Planning

### What changed?

- Reviewed the MVP PRD and build instructions.
- Created an initial architecture and design-system proposal.
- Created an implementation sprint plan.

### Why was it changed?

- The workspace contained no application code or existing framework.
- The PRD requires an implementation plan, architecture, ERD proposal and implementation milestones before coding.
- Phase 0 must be demonstrated and approved before later MVP features begin.

### What files, components, pages, APIs, tables, assets or flows were affected?

- Added [ICT_GUARDIAN_ARCHITECTURE_AND_DESIGN.md](../architecture/ICT_GUARDIAN_ARCHITECTURE_AND_DESIGN.md).
- Added [ICT_GUARDIAN_SPRINT_PLAN.md](../planning/ICT_GUARDIAN_SPRINT_PLAN.md).
- No application components, APIs, database tables or assets were changed.

### What was introduced?

- Recommended Next.js, FastAPI and PostgreSQL architecture.
- Proposed tenant-isolation, agent, monitoring, alert, ticket and audit boundaries.
- Proposed visual direction based on the supplied design inspiration.
- An 8-sprint implementation sequence with exit gates.
- A smallest-safe Sprint 1 foundation scope.

### What broke?

- Nothing. No application code exists to regress.

### What was fixed before moving forward?

- No implementation moved forward.
- The planning outputs identify open decisions before architecture approval.

### Assumptions clarified or removed

- Supabase Auth or an equivalent managed provider is only a planning recommendation.
- TCP availability checks are preferred for the initial pilot, with ICMP optional.
- Linux-first agent support is a planning assumption, not approved scope.
- Email implementation remains provider-dependent.
- Billing and later commercial features remain outside the MVP implementation sequence.

### Technical debt and future refactors

- Architecture diagrams and ERD require approval and formal diagram files.
- Telemetry and audit retention periods require product-owner approval.
- Final hosting, authentication, agent OS and email provider choices remain open.
- The implementation repository and test structure do not yet exist.

### Next recommended step

- Complete Sprint 0 decisions.
- Obtain approval for the Phase 0 architecture.
- Start only Sprint 1 and stop at its tenant-isolation exit gate.

## 2026-11-29 - Sprint 1 Approval and Local Development Decision

### What changed?

- The product owner approved the Next.js/React/TypeScript, FastAPI and PostgreSQL stack.
- The product owner approved Supabase Auth and selected a local Supabase CLI + Docker stack.
- Production hosting was explicitly deferred; Sprint 1 development must be local-only.
- The product owner authorized installation of required developer tools.
- Updated the architecture and sprint plan to record these decisions and the current setup blocker.

### Why was it changed?

- Sprint 1 requires an explicit authentication and local development architecture before scaffold work begins.
- The user requested that uncertainties be raised rather than resolved by assumption.

### What files, components, pages, APIs, tables, assets or flows were affected?

- Updated [ICT_GUARDIAN_ARCHITECTURE_AND_DESIGN.md](../architecture/ICT_GUARDIAN_ARCHITECTURE_AND_DESIGN.md).
- Updated [ICT_GUARDIAN_SPRINT_PLAN.md](../planning/ICT_GUARDIAN_SPRINT_PLAN.md).
- No application code, APIs or database migrations have been created.

### What was introduced?

- Approved local development architecture: Next.js web app, FastAPI API and local Supabase Auth/PostgreSQL.
- Production hosting decision deferred.

### What broke or is blocked?

- No application behaviour changed.
- Sprint 1 implementation is blocked because Node.js and Python are unavailable, Docker and Supabase CLI are unavailable, Windows Subsystem for Linux is not installed, firmware virtualization is disabled, and the active Windows session lacks administrator rights.
- User-scoped Node.js installation was attempted but winget reported no applicable installer for that scope.
- Docker/WSL setup cannot be completed from the current non-administrator session with virtualization disabled.

### What was fixed before moving forward?

- No application code was started, avoiding an untestable partial authentication scaffold.
- The approved decisions and blocker were recorded.

### Assumptions clarified or removed

- “Local-only” means the web app, API, Supabase Auth and PostgreSQL are to run locally through the Supabase CLI/Docker stack.
- A hosted Supabase development project is not authorized as a substitute.
- Production hosting remains intentionally undecided.

### Technical debt and future refactors

- None introduced in application code.
- Sprint 1 remains pending until prerequisites are installed and local Supabase starts successfully.

### Verification performed and next recommended step

- Confirmed the Git worktree is clean before implementation.
- Confirmed Windows 11 Pro, no Node.js/Python/Docker/Supabase CLI commands available, no WSL installation, firmware virtualization reported disabled, and no administrator privileges in the active session.
- Ask the product owner to enable firmware virtualization and arrange an administrator session for WSL2/Docker Desktop, or to install the approved local prerequisites manually.
- Resume with runtime installation, local Supabase startup, then Sprint 1 scaffold and acceptance tests.

## 2026-11-29 - Sprint 1 Foundation Implementation

### What changed?

- Added the Next.js web application, FastAPI API, Python environment, Supabase local configuration and PostgreSQL migration for Sprint 1.
- Added sign-in, sign-out, password-recovery UX, protected frontend routing, bearer-token API authentication and organisation membership lookup.
- Added organisation, membership and audit SQL tables with tenant RLS and ordinary authenticated-user write revocation.
- Added focused auth and cross-tenant negative tests, CI, environment examples and local setup documentation.

### Why was it changed?

- The approved Sprint 1 scope required a reproducible implementation and a demonstrated tenant-isolation gate.
- Local Node.js, Python and Docker Desktop were available when implementation resumed; the local Supabase stack was started successfully with non-conflicting ports.

### What files, components, pages, APIs, tables, assets or flows were affected?

- Added `apps/web/` Next.js sign-in, protected dashboard and proxy session checks.
- Added `apps/api/` FastAPI health, readiness, authenticated user and organisation detail/audit routes.
- Added `supabase/migrations/202611290001_sprint1_foundation.sql` with organisations, memberships, audit entries and RLS.
- Added CI, environment examples, setup documentation and package manifests.

### What was introduced?

- Supabase Auth for the local sign-in and recovery flow.
- Server-side JWT verification and membership-derived organisation context.
- Generic credential errors and account-existence-safe recovery copy.
- Cross-tenant 404 responses and audit action recording for organisation members.

### What broke, if anything?

- The first Next.js build lacked public Supabase environment values.
- The initial Next.js 15.5.2 pin had a known vulnerability and was replaced with Next.js 16.4.6.
- Supabase's default ports conflicted with Windows reserved port ranges, so its local configuration was moved to 15421/15423/15424/15432.

### What was fixed before moving forward?

- Added `.env.local` guidance and build-time public configuration.
- Upgraded Next.js and confirmed the production build.
- Applied the database migration and kept the local stack running.

### Assumptions clarified or removed

- Sprint 1 organisations are represented by UUIDs and membership by active user/organisation rows.
- Roles are owner, admin, operator and viewer; role-specific UI behavior remains bounded to Sprint 2 and later.
- Bearer access tokens are the server-side API session mechanism for this foundation.

### Technical debt and future refactors

- Frontend organisation selection and organisation data UI remain for later sprints.
- Database row membership checks should later move behind explicit database functions/policies where useful.
- Recovery, sign-in and sign-out should be end-to-end exercised against the running local Supabase instance before manual exit-gate approval.

### What needs to be refactored later?

- Add organisation switcher and richer account/session state.
- Add complete end-to-end browser tests once organisation seed workflows exist.
- Review migration rollback and production-ready secrets before any hosted deployment.

### What is the next recommended step?

- Run the local web/API services, create synthetic Organisation A and Organisation B users/memberships, and demonstrate the tenant-isolation exit gate.
