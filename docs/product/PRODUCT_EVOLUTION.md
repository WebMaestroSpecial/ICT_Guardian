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

## 2026-12-01 - Sprint 3-8 MVP Implementation Continuation

### What changed?

- Verified and tightened the existing Sprint 3-8 dashboard, availability, agent, alert and ticket implementation.
- Added dashboard refresh behavior after data mutations.
- Added organisation-admin ticket assignment and ticket status controls.
- Allowed assigned technicians to update an assigned ticket, while retaining organisation-admin-only assignment.

### Why was it changed?

- The MVP implementation already contained most Sprint 3-8 routes and models, but the dashboard did not refresh immediately after mutations and the ticket API prevented assigned technicians from updating their own tickets.
- The continuation work closes these integration gaps and makes the existing sprint implementation usable end-to-end.

### What files, components, pages, APIs, tables, assets or flows were affected?

- Updated `apps/api/app/tickets.py`.
- Updated `apps/web/app/dashboard/page.tsx`.
- Updated `apps/api/tests/test_sprints3_to8.py`.
- Existing Sprint 3-8 migrations, API modules and synthetic tests remain in place.

### What was introduced?

- Ticket update permission checks that distinguish organisation admins from assigned technicians.
- Dashboard state refresh after device, member, settings, alert and ticket mutations.
- Ticket assignee and status controls in the organisation dashboard.

### What broke or is blocked?

- Manual local Supabase/browser exit gates remain dependent on Docker availability and synthetic organisation/user data.
- Sprint 8 production backup, restore, HTTPS, deployment and monitoring gates remain operationally deferred.

### What was fixed before moving forward?

- Prevented unassigned or cross-tenant ticket updates from being incorrectly treated as permitted technician mutations.
- Added focused ticket update model coverage.

### Assumptions clarified or removed

- Organisation owners/admins manage ticket assignment.
- Assigned operators (technicians) may update status on tickets assigned to them.
- Other organisation members can comment and read tickets, subject to tenant membership.

### Technical debt and future refactors

- Add complete ticket comment controls and a dedicated ticket detail experience.
- Add agent enrolment and telemetry controls to the dashboard.
- Rehearse local database migration and browser acceptance gates with synthetic users.

### Verification performed and next recommended step

- API and web test/build/lint suites must be rerun after the continuation changes.
- Complete focused API integration tests for technician assignment/status behavior.
- Run the local Supabase and browser end-to-end acceptance scenario, then document any remaining production-pilot blockers.

## 2026-11-30 - Sprint 2 Organisation and Device Foundation

### What changed?

- Added organisation timezone settings and organisation-scoped membership management for existing Supabase users.
- Added owner/admin mutation controls and operator/viewer read-only behavior.
- Added organisation-scoped device create, list, detail, edit, archive and search/filter APIs and dashboard flows.
- Added the Sprint 2 PostgreSQL migration for timezone and device data, uniqueness constraints and member RLS.

### Why was it changed?

- The Sprint 2 exit gate requires organisation Admins to manage members and devices safely, with cross-tenant denial and auditable changes.
- Invitation delivery remains deferred because provider and invitation rules are not approved.

### What files, components, pages, APIs, tables, assets or flows were affected?

- Updated `apps/api/app/organisations.py` and `apps/api/app/main.py`.
- Added `apps/api/app/devices.py`.
- Updated `apps/web/app/dashboard/page.tsx` and web auth tests.
- Added `apps/api/tests/test_sprint2.py`.
- Added `supabase/migrations/202611300002_sprint2_organisation_devices.sql`.
- Updated setup documentation in `README.md`.

### What was introduced?

- Organisation timezone settings and membership role/deactivation workflows.
- Owner-only assignment or modification of owner memberships.
- Device required-field and IP validation, organisation-scoped identity uniqueness and archive instead of hard-delete behavior.
- Audit entries for organisation settings, membership, device and archive changes.

### What broke or is blocked?

- The Sprint 2 implementation is local-only and requires the local Supabase database.
- The build-time and manual-browser exit gate may require synthetic users and memberships in the local Supabase instance.
- Member invitation delivery is not implemented.

### What was fixed before moving forward?

- Corrected the dashboard member-role control type narrowing that prevented the production Next.js build.
- Corrected the add-member API response to return an actual boolean active value.
- Extended Sprint 2 focused tests for blank required device update fields.

### Assumptions clarified or removed

- Membership invitations are out of scope until provider and invitation behavior are approved.
- The existing Supabase Auth user UUID is used to add a member in this foundation sprint.
- Device archive is reversible only through active-list inclusion semantics; no unarchive operation is included in Sprint 2.

### Technical debt and future refactors

- Add direct end-to-end browser coverage for organisation settings, members and devices.
- Add unarchive support if it becomes operationally required.
- Audit writes and mutations should be made in a shared transaction for stronger consistency.
- Member list and role controls need final empty/error/loading UX review in Sprint 3.

### Verification performed and next recommended step

- Sprint 2 API tests and web tests pass.
- Web lint passes.
- Apply or reset the Sprint 2 migration, start the API and web applications, and demonstrate create/archive device and cross-tenant denial.

## 2026-11-30 - Sprints 3 through 8 MVP Implementation

### What changed?

- Added organisation dashboard summary counts for devices, alerts and open tickets.
- Added TCP availability checks with three-failure offline and two-success online thresholds.
- Added one-time agent enrolment credentials, credential revocation, heartbeat and bounded telemetry.
- Added deduplicated offline alerts with acknowledge and resolve transitions.
- Added organisation-scoped ticket creation, assignment, status transitions and comments.
- Added organisation audit-log read API, API rate limiting and security response headers.
- Added pilot deployment, rollback, backup, agent and monitoring operations guidance.

### Why was it changed?

- The user requested continuation through the final planned sprint.
- The implemented slices preserve the Sprint 1 tenant-isolation model and extend it across every MVP
  tenant-owned workflow.

### What was introduced?

- Availability, telemetry, agent, alert, notification, ticket and comment database models.
- Organisation-scoped APIs for dashboard, monitoring, agents, alerts and tickets.
- SHA-256-only persistence for agent credentials.
- Recovered-target alert resolution and deduplicated offline alert updates.
- Organisation audit API limited to active organisation membership.

### What broke or is blocked?

- Docker Desktop and the local database daemon are unavailable in the current environment, so the
  new migration and database-backed integration flows cannot be applied or exercised here.
- Email notification delivery is not enabled because no provider was approved or configured.
- Full monitoring scheduling and outbound agent deployment remain operational integrations rather
  than always-running local workers.
- Production hosting, HTTPS termination, backups and restore infrastructure remain deferred.

### What was fixed before moving forward?

- Added bounded telemetry validation and organisation-scoped credential lookup.
- Added explicit active membership and mutation-role checks to organisation APIs.
- Added security headers and a basic per-client request limiter.
- Added focused model and credential tests.

### Assumptions clarified or removed

- The availability worker calls only a registered IP address and port 443.
- Alert deduplication is keyed by organisation and device-offline identity.
- Tickets are assigned only to active owner, admin or operator members.
- The MVP uses no remote commands, SMS, WhatsApp, billing or advanced monitoring features.
- Agent credentials are displayed only at enrolment and thereafter represented only by a hash.

### Technical debt and future work

- Replace the process-local rate limiter with a shared gateway or cache in hosted deployment.
- Make alert and monitoring state changes atomic where database consistency is critical.
- Schedule availability checks through a durable dedicated worker.
- Add complete browser tests for dashboard, alert, ticket and agent journeys.
- Configure a notification provider and notification delivery retry.
- Add persistent migration/restore automation and production health alerting.

### Verification performed

- API unit tests cover Sprint 3-6 request models, credential hashing and bounded telemetry.
- Web tests, lint and production build must pass after the next verification run.
- Docker Desktop and local Supabase are now running.
- The Sprint 3-8 migration applied successfully through `supabase db reset`.
- Live synthetic verification passed for Organisation A dashboard, cross-tenant 404 denial,
  agent heartbeat/telemetry, the three-failure offline transition, ticket resolution and
  viewer mutation denial.

### Next recommended step

- Configure a notification provider if operational email is required.
- Rehearse HTTPS, backup/restore and production rollback outside the local environment.
