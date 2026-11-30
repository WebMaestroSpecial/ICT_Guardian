# Abidem ICT Guardian - Architecture and Design System

## Status

- Document type: Architecture proposal
- Product: Abidem ICT Guardian
- PRD baseline: MVP v1.0
- Initial market: Nigeria
- Current repository state: Documentation and design assets only
- Implementation state: Sprint 1 complete; tenant-isolation foundation verified

This document records the proposed architecture and subsequent product-owner approvals. Sprint 1 implementation is complete and the local tenant-isolation exit gate is verified.

## 1. Repository Review

The workspace currently contains:

- `Product Docs/AbidemVentureGuardian_MVP_PRD`
- `Product Docs/Design Inspiration.png`
- Universal app-building instructions
- Code-writing instructions
- Code-QA instructions
- Universal SEO instructions

There is no existing:

- Application source code
- Framework scaffold
- Package manifest
- Database migration system
- Test suite
- Git repository
- Deployment configuration

The PRD therefore remains the source of truth for product scope. No existing code or conventions need to be preserved.

## 2. Product Outcome

Abidem ICT Guardian is an IT operations visibility and workflow product for organisations that need to:

- Register and organise IT assets and monitored devices.
- Determine whether enrolled devices are reachable.
- View basic server health metrics through an explicitly installed agent.
- Receive, acknowledge and resolve monitoring alerts.
- Create, assign and resolve IT support tickets.
- Maintain a basic asset inventory.

The MVP does not include endpoint protection, SIEM, vulnerability scanning, remote shell access, patch management, backups, SNMP, SMS, WhatsApp or billing.

## 3. Recommended Architecture

### 3.1 Technology Stack

| Concern | Proposed implementation | Status |
|---|---|---|
| Web frontend | Next.js, React and TypeScript | Approved |
| Backend API | Python and FastAPI | Approved |
| Database | PostgreSQL | Approved |
| Authentication | Supabase Auth | Approved; local instance selected |
| Background work | Dedicated lightweight worker/queue | Needed for monitoring and notifications |
| Monitoring agent | Python outbound HTTPS agent | Linux-first proposal; Windows approval required |
| Charts | Recharts | Recommended |
| Email | Configurable provider | Provider-dependent |
| Source control | GitHub | Repository setup required |
| Development services | Local Supabase Auth and PostgreSQL via Supabase CLI and Docker | Approved; blocked on Docker/WSL prerequisites |
| Production deployment | Hosting not selected | Deferred; requires cost, region and operations review |

### Product-owner decisions (2026-11-29)

- Approved the Next.js + React + TypeScript frontend, FastAPI backend and PostgreSQL database.
- Approved Supabase Auth.
- Selected a local Supabase stack using the Supabase CLI and Docker for development.
- Selected local-only development hosting for Sprint 1; production hosting remains deferred.
- Authorized installation of required developer tools.
- Local Docker setup is currently blocked because firmware virtualization is disabled and the active Windows session does not have administrator privileges.

### 3.2 Logical Components

```text
Next.js web application
  -> FastAPI application API
       -> Authentication and session layer
       -> Organisation and membership services
       -> Device and asset services
       -> Alert services
       -> Ticket services
       -> Audit services
       -> PostgreSQL
       -> Agent enrolment and telemetry endpoints

Dedicated monitoring worker
  -> Registered availability targets
  -> Availability result processing
  -> Alert state processing
  -> Email notification provider

Customer monitoring agent
  -> Outbound HTTPS heartbeat
  -> Outbound HTTPS metrics
  -> Revocable credential
```

### 3.3 Architectural Boundaries

- Web requests must not execute long monitoring operations.
- Availability checks must run in a dedicated worker.
- Critical authorisation must be enforced by the API and database, not by hidden UI controls.
- Tenant identity must be derived from the authenticated session and organisation membership.
- Agent credentials must be hashed or stored through a secure managed mechanism.
- Telemetry must be validated, bounded and rate-limited.
- Agent communication must accept metrics and heartbeats only; it must not accept remote commands.
- Timestamps must be stored in UTC and rendered in organisation-local time.
- API responses must use consistent JSON success and error shapes.
- Logs must include request or correlation IDs without credentials or private payloads.

## 4. Proposed Folder Structure

```text
apps/
  web/
    app/
    components/
    features/
    lib/
    styles/
  api/
    app/
      api/
      core/
      modules/
        auth/
        organisations/
        users/
        devices/
        monitoring/
        alerts/
        tickets/
        assets/
        audit/
        notifications/
      schemas/
      services/
      tests/
  agent/
    src/
    tests/

docs/
  architecture/
  product/
  deployment/
  runbooks/

packages/
  shared-types/
```

The exact monorepo arrangement should remain proportional to the MVP. The API modules should own domain logic instead of placing it in route handlers or frontend components.

## 5. Tenant and Security Model

### 5.1 Roles

| Role | Scope |
|---|---|
| Platform Super Admin | Entire platform; privileged access audited |
| Organisation Owner/Admin | One organisation; manage organisation settings, users, devices, tickets and assets |
| IT Technician | Assigned organisation(s); view monitoring data and manage permitted devices/tickets |
| Read-only Viewer | One organisation; view only |

A user may belong to multiple organisations. Server-side code must verify organisation membership and role for every protected request.

### 5.2 Tenant Isolation

Tenant-owned tables must include `organisation_id` or an enforceable tenant-scoped parent relationship.

Every organisation-scoped request must:

1. Authenticate the user.
2. Resolve the organisation context.
3. Verify active membership.
4. Verify the required role or permission.
5. Apply the organisation constraint to the database query.
6. Record security-sensitive operations in the audit trail.

Security tests must attempt cross-tenant access to:

- Devices and assets.
- Availability and telemetry.
- Alerts.
- Tickets and comments.
- Organisation users and memberships.
- Audit records.

### 5.3 Credential and Data Rules

- Never store raw agent credentials.
- Store only a secure hash or managed credential reference.
- One-time agent credential display, with revocation, is required.
- Never expose database credentials or service-role credentials in browser code.
- Never commit real secrets or customer data.
- Use synthetic data in development and testing.
- Validate and normalise all external input.
- Maintain TLS verification at all times.
- Add authentication and telemetry rate limiting.

## 6. Initial ERD

```text
User 1 --- * OrganisationMembership * --- 1 Organisation
Organisation 1 --- * Device/Asset
Organisation 1 --- * Agent
Device/Asset 1 --- * Agent
Organisation/Device 1 --- * TelemetrySample
Organisation/Device 1 --- * AvailabilityCheck
Organisation/Device 1 --- * Alert
Alert 1 --- * AlertEvent
Organisation 1 --- * Ticket
Ticket 1 --- * TicketComment
Organisation/Device 1 --- * AuditLog
Organisation 1 --- * Notification
```

### Initial Entities

| Entity | Core fields |
|---|---|
| User/Profile | ID, auth provider ID, display name, email |
| Organisation | ID, name, status, timezone, created timestamp |
| Membership | Organisation ID, user ID, role, status |
| Device/Asset | Organisation ID, name, type, hostname, IP, OS, location, monitoring status, archived timestamp |
| Agent | Organisation ID, device ID, credential reference, version, last-seen timestamp, revoked timestamp |
| TelemetrySample | Organisation ID, device ID, metric type, value, unit, recorded timestamp |
| AvailabilityCheck | Organisation ID, device ID, result, latency, checked timestamp, method |
| Alert | Organisation ID, device ID, type, severity, status, summary, first/last occurrence |
| AlertEvent | Alert ID, actor ID, action, timestamp, minimal metadata |
| Ticket | Organisation ID, ticket number, subject, description, category, priority, status, assignee, linked device |
| TicketComment | Organisation ID, ticket ID, author ID, body, timestamp |
| AuditLog | Organisation ID, actor ID, action, target type, target ID, timestamp, minimal metadata |
| Notification | Organisation ID, event type, recipient, channel, status, attempt timestamp, error summary |

The ERD and migration set must be reviewed before any schema is applied. Telemetry retention and scaling must be defined before the telemetry volume grows beyond the pilot.

## 7. Monitoring Design

### Availability

The implementation should initially monitor only explicitly registered and authorised targets.

Recommended availability defaults, pending approval:

- 60-second interval.
- 3-second timeout.
- Offline after three consecutive failures.
- Online after two consecutive successes.
- Unknown when no recent result exists or monitoring is unavailable.

The PRD permits ICMP or TCP availability checks. TCP checks are the safer implementation proposal for predictable pilot behaviour. ICMP must remain optional because it is commonly blocked by networks.

The system must distinguish:

- Target offline.
- Target unreachable.
- Monitoring service unavailable.
- Monitoring result stale or unknown.

Repeated failed checks must update or deduplicate an alert rather than create an alert for every failed check.

### Monitoring Agent

The agent should:

- Use explicit, customer-authorised installation.
- Initiate outbound HTTPS only.
- Use a unique, revocable credential.
- Report agent version, device identity, hostname, OS, last-seen time, CPU, memory and disk capacity/usage.
- Queue only a bounded amount of data during an outage.
- Retry with backoff.
- Disable TLS verification only through no supported or valid configuration path.
- Collect no file contents, keystrokes, browser history, passwords or employee activity.
- Accept no remote commands.

Credential revocation must make enrolment, heartbeat and telemetry ingestion fail immediately.

## 8. Alert Lifecycle

Alert statuses:

- Open
- Acknowledged
- Resolved

The model should preserve:

- Organisation and device context.
- Severity and summary.
- First and last occurrence.
- Current status.
- Actor and timestamp for acknowledgement.
- Actor and timestamp for resolution.
- Alert event history for important state transitions.

The implementation should use a deduplication key or documented update rule so repeated offline checks do not create duplicate alerts.

## 9. Ticket Lifecycle

Ticket statuses:

- New
- In Progress
- Waiting for Customer
- Resolved
- Closed

The ticket model must support:

- Organisation-scoped creation and retrieval.
- Category and priority.
- Optional linked asset/device.
- Technician assignment.
- Comments and update history.
- Status and assignment audit records.

Status changes and assignment changes must be permission-checked and recorded in the audit trail.

## 10. Notifications and Audit

### Notifications

The MVP should support:

- Critical alert email notifications when configured.
- Key ticket-event email notifications when configured.
- Always-available in-app alert and ticket state.

Notification provider failures must not remove the in-app event or prevent ticket/alert workflows. Delivery status and a non-secret error summary should be retained for authorised administrators.

SMS and WhatsApp notifications are out of scope.

### Audit

The basic audit trail must cover:

- Sign-in and sign-out where practical.
- Organisation membership changes.
- Device and asset changes.
- Agent enrolment and revocation.
- Alert acknowledgement and resolution.
- Ticket assignment and status changes.
- Platform-admin access to tenant data.

Audit entries must exclude passwords, tokens, secrets and full sensitive payloads.

## 11. UI and Design System

### Visual Direction

The design inspiration establishes a restrained dark operational interface:

- Dark navy application surfaces.
- Cyan for primary highlights and links.
- Green for healthy or online status.
- Amber for warning status.
- Red for offline or critical status.
- Thin borders and subtle shadows.
- Compact, readable operational layouts.
- Status text and icons alongside colour.

The public page should answer in the first viewport:

- What the product is.
- Who it is for.
- Why it matters.
- What the visitor can do next.

The dashboard should prioritise operational status and the next action rather than decorative visualisation.

### Design Tokens

| Token type | Initial direction |
|---|---|
| Canvas | Very dark navy |
| Raised surface | Dark blue-grey |
| Border | Low-contrast blue-grey |
| Primary accent | Cyan-green |
| Success | Green |
| Warning | Amber |
| Critical | Red |
| Unknown | Muted grey |
| Text primary | Off-white |
| Text secondary | Muted light blue-grey |

Final brand colours must use the approved Abidem Venture brand assets. The design must maintain accessible contrast and must not rely on colour alone for status.

### Navigation

Primary navigation:

- Overview
- Devices
- Alerts
- Tickets
- Assets
- Users and Organisation Settings

Navigation visibility must be role-dependent and backed by server-side permissions.

### Required Pages

- Sign-in and account recovery.
- Organisation onboarding.
- Overview dashboard.
- Device list and detail.
- Add/register device flow.
- Alerts list and detail.
- Ticket list, detail and create flow.
- Asset inventory and detail.
- User and membership management.
- Profile and organisation settings.

### Required UX States

Every important view or action must cover:

- Loading.
- Empty.
- Success.
- Validation.
- Error.
- Retry or recovery.
- Permission denied.
- Processing or disabled states.
- Mobile and tablet layouts.
- Slow-network behaviour.

## 12. API Contract

The API must expose versioned, documented endpoints for:

- Authentication/session integration.
- Organisation and membership management.
- Dashboard summaries.
- Device/asset CRUD and archive.
- Availability and telemetry history.
- Agent enrolment, heartbeat and telemetry.
- Alert list, detail, acknowledgement and resolution.
- Ticket list, create, detail, update, comment and assignment.
- Authorised audit retrieval.

API requirements:

- Consistent JSON response and error formats.
- Request body and query validation.
- Paginated collection endpoints.
- Appropriate HTTP status codes.
- OpenAPI documentation.
- Request/correlation identifiers.
- No secret or internal stack trace exposure.

## 13. SEO and Public Pages

The public website or marketing landing page must include:

- One primary `h1`.
- Logical heading structure.
- Clear product value and audience.
- Specific operational benefits.
- Proof or use cases only when supported.
- FAQ or objection sections where useful.
- Clear call to action.
- Internal links.
- Unique title and meta description.
- Canonical URL.
- Open Graph metadata.
- Optimised, accessible images.

Private dashboards and APIs must not be exposed to public indexing. The implementation should use SSR or static rendering where appropriate for public SEO content.

## 14. Non-Functional Requirements

### Security

- Server-side authorisation on every protected route.
- OWASP Top 10 controls.
- HTTPS in production.
- Managed secrets and environment variables.
- Dependency vulnerability scanning.
- Authentication and telemetry rate limiting.
- Incident response and credential revocation documentation.

### Privacy

- Collect only operationally necessary data.
- No employee surveillance functionality.
- Define retention for telemetry, alerts, tickets and audit records.
- Provide customer export and deletion procedures.
- Complete Nigerian data-protection review before production.
- Repeat jurisdictional review before international expansion.

### Reliability

- Agent and internet outages must not crash the platform.
- Retries and duplicate events must be tolerated.
- Use bounded queues and retry backoff.
- Distinguish monitoring service failure from target failure.
- Document database backup and restore.
- Test database restoration before pilot.

### Performance

- Typical dashboard/API reads should target p95 below 2 seconds for up to 100 pilot devices under defined test conditions.
- Paginate devices, alerts and tickets.
- Avoid unbounded queries and large telemetry payloads.
- Revise performance targets from pilot evidence.

### Observability

- Structured logs.
- Request/correlation IDs.
- Application health and readiness endpoints.
- Worker health and queue visibility.
- Error monitoring.
- Audit visibility for authorised administrators.

## 15. Implementation Phases

### Phase 0 — Engineering Foundation

Deliverables:

- Repository and development environment.
- Configuration and secret-management conventions.
- PostgreSQL migrations and seed/demo data.
- Authentication and session handling.
- Organisation membership and role model.
- Server-side organisation and role authorisation.
- Application shell and navigation.
- Error handling.
- Audit foundation.
- Lint, formatting, test and CI setup.

Exit gate:

- A valid user can sign in.
- The user can access only an authorised organisation.
- Protected routes and APIs reject unauthorised and unauthenticated access.
- Critical cross-tenant tests pass.
- Basic CI checks pass.

### Phase 1 — Core IT Operations MVP

Deliverables:

- Organisation and user management.
- Dashboard.
- Device and asset inventory.
- Availability monitoring.
- Agent enrolment and telemetry.
- Alert lifecycle.
- Ticket lifecycle.
- Basic email notifications when configured.
- Operational audit trail.

Exit gate:

- A pilot organisation can register assets.
- A device can be monitored.
- Supported agent metrics can be visible.
- An offline transition can create an alert.
- An authorised user can acknowledge and resolve the alert.
- A technician can create and resolve a ticket.
- Other organisations cannot access tenant records.

### Phase 2 — Pilot Hardening

Includes:

- Reporting and date filters.
- Configurable alert rules.
- Agent reconnect and backfill diagnostics.
- Maintenance windows.
- Asset and ticket exports.
- Invitation workflow.
- Operational monitoring and restore testing.
- Security review and pilot fixes.

### Phase 3 — Commercial Expansion

Deferred:

- Billing and subscriptions.
- Backup integrations.
- SNMP.
- SMS and WhatsApp.
- Scheduled reports and webhooks.
- Internationalisation and regional hosting.
- Advanced security integrations.

## 16. Recommended Phase 0 Increment

Before application development begins, the product owner must approve the following high-risk choices:

1. Authentication provider.
2. Hosting provider and region.
3. Availability method.
4. Monitoring threshold defaults.
5. Agent OS support.
6. Email provider.
7. Data retention periods.
8. Pilot segment and support model.

The smallest safe implementation increment is:

1. Create the Next.js, FastAPI and PostgreSQL project structure.
2. Add configuration and environment documentation.
3. Integrate the approved authentication provider.
4. Implement organisations and memberships.
5. Implement server-side role checks.
6. Implement protected application shell and organisation context.
7. Add audit foundation.
8. Add cross-tenant isolation tests.
9. Add health endpoints and CI checks.

This increment must pass and receive review before devices, agent telemetry, alerts or tickets are implemented.

## 17. Open Decisions

| Decision | Current recommendation | Blocks |
|---|---|---|
| Hosting provider and region | Select after cost, data-location and operations comparison | Deployment and production retention |
| Authentication | Supabase Auth or equivalent managed provider | Phase 0 |
| Agent OS support | Linux-first for the initial pilot | Agent implementation |
| Availability method | TCP by default; optional ICMP where supported | Monitoring implementation |
| Monitoring defaults | 60-second interval, 3-second timeout, 3 failures/2 successes | Alert implementation |
| Email provider | Select and approve provider cost | Notification implementation |
| Pilot segment | SMEs and private educational institutions | Onboarding and operating procedures |
| Brand assets | Approved Abidem Venture colours, logo and domain | Final visual implementation |
| Data retention | Define telemetry, alert, ticket and audit periods | Telemetry schema and operations |
| Pricing | No billing for MVP | Deferred Phase 3 |
| Support model | Confirm Abidem Venture staff, customer staff or both | Ticket permissions/workflows |
| Regulatory review | Complete privacy, contract and Nigerian data obligations review | Production launch |

## 18. Verification Strategy

Automated verification should cover:

- Authentication success, failure and account recovery.
- Protected API and route rejection.
- Cross-tenant list, read, update and delete attempts.
- Role and membership boundaries.
- Device validation and archive behaviour.
- Availability threshold transitions.
- Agent enrolment, revocation and malformed telemetry.
- Alert threshold, deduplication and lifecycle transitions.
- Ticket validation, assignment and status transitions.
- Audit record creation and read permissions.
- Notification delivery and provider-failure behaviour.

The end-to-end pilot scenario must prove:

1. An Organisation Admin signs in and selects the organisation.
2. The Admin registers a device.
3. The authorised agent reports metrics.
4. The dashboard displays the latest state.
5. An unavailable test target creates an alert.
6. The Admin acknowledges the alert.
7. The Admin creates a linked support ticket.
8. A Technician resolves the ticket.
9. The device recovers and the alert lifecycle updates appropriately.
10. Another organisation cannot access the device, alert or ticket.
11. The relevant actions are visible in the authorised audit trail.
