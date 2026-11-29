# ABIDEM ICT GUARDIAN
## Product Requirements Document (PRD) — MVP v1.0

**Status:** Draft for implementation  
**Product owner:** Abidem Venture  
**Initial market:** Nigeria; international expansion later  
**Audience:** AI coding agent, product owner, developers and QA testers  
**Category:** Multi-tenant SaaS IT infrastructure monitoring and management

**Tagline:** Monitor. Protect. Manage. Maintain.

---

## 1. Document purpose and instructions to the AI coding agent

This PRD is the primary product specification for the Abidem ICT Guardian MVP. The coding agent must treat it as the source of truth for scope, implement incrementally, and stop for product-owner approval before major architecture changes, paid third-party services, destructive migrations or scope expansion.

- Inspect the existing repository before editing; report its framework, structure, dependencies and existing code.
- Do not generate the entire application in one pass. Propose a plan, folder structure, architecture and ERD first.
- Implement only the current approved phase. Do not begin later phases until the current phase passes its exit gate.
- After each increment, report files changed, setup commands, migrations, tests run, results, limitations and open decisions.
- Never commit secrets, credentials, API keys, private keys or real customer data. Use synthetic data in development.
- Never disable TLS verification, bypass authentication/tenant checks, add hidden surveillance or introduce arbitrary remote command execution.
- Never claim completion unless acceptance criteria and relevant tests pass. Ask when requirements conflict or are materially ambiguous.

## 2. Product vision and positioning

Product: Abidem ICT Guardian. Parent business: Abidem Venture. Tagline: Monitor. Protect. Manage. Maintain.

Positioning: An affordable, straightforward IT infrastructure monitoring and management platform for growing businesses that need visibility into devices, servers, network availability and IT support activities without operating a large in-house IT department.

### Problem statement

Small and medium-sized organisations depend on computers, servers, network equipment and internet connectivity but may lack continuous visibility into infrastructure health and availability. Problems are often discovered only after employees report an outage. IT support requests, equipment records and maintenance activities may be tracked informally or across disconnected tools.

### MVP outcome

1. Register and organise an organisation's IT assets and monitored devices.
2. See whether enrolled devices are reachable.
3. View basic server health metrics where a supported agent is installed.
4. Receive, investigate, acknowledge and resolve alerts.
5. Record, assign and track IT support tickets.
6. Maintain a basic IT asset inventory.

Boundary: The MVP is an IT operations visibility and workflow product. It is not an endpoint protection suite, SIEM, vulnerability scanner, remote administration tool, backup product, or guarantee against cyberattacks.

## 3. Goals, non-goals and success measures

### MVP goals

- Deliver a working, secure, multi-tenant web application.
- Support organisation accounts and role-based access.
- Provide device inventory and availability monitoring.
- Provide basic server metrics through an explicitly installed, outbound-only monitoring agent.
- Generate, display, acknowledge and resolve monitoring alerts.
- Provide IT support ticket workflow and basic asset inventory.
- Establish an extensible architecture without overengineering.

### Non-goals for MVP

- Automated vulnerability scanning, penetration testing, antivirus, EDR, ransomware prevention, SIEM/SOAR.
- Remote desktop, remote shell, arbitrary command execution or unattended configuration changes.
- Automated patch management; backup execution or restoration.
- Full network topology discovery or universal SNMP monitoring.
- Native mobile applications; SMS, WhatsApp or push notifications.
- Subscription billing, payment integration, invoicing or tax calculation.
- AI diagnosis, autonomous remediation or public customer marketplace.

### Initial pilot targets (not guarantees or SLAs)

| Measure | Initial target |
| --- | --- |
| Pilot organisations | 3 |
| Willingness to pay | At least 2 pilot organisations express willingness to pay or enter a paid pilot |
| Availability agreement | At least 95% agreement with known test-device state in a controlled test set |
| Alert display latency | At least 95% of test alerts displayed within 2 minutes under normal conditions |
| Ticket retention | 100% of pilot tickets retained and associated with the correct organisation |
| Tenant isolation | No known cross-tenant data exposure in security tests |

Approve measurement methods and test conditions before treating these targets as contractual service levels.

## 4. Target users and roles

Initial market: Nigerian SMEs and private educational institutions with small IT estates and limited internal IT staffing.

| Role | Scope | Main permissions |
| --- | --- | --- |
| Platform Super Admin | Entire platform | Manage organisations/platform settings; privileged access audited |
| Organisation Owner/Admin | One organisation | Manage organisation settings, users, devices, tickets and assets |
| IT Technician | Assigned organisation(s) | View monitoring data and manage devices/tickets as permitted |
| Read-only Viewer | One organisation | View dashboards, devices, alerts, tickets and assets without changing them |

A user may belong to multiple organisations. Authorisation MUST be checked server-side for every tenant-scoped request.

## 5. Phased feature prioritisation

MoSCoW: P0 = Must have for MVP pilot; P1 = Should have; P2 = Could have later; Out of scope = excluded.

### Phase 0 — Engineering foundation (P0)

- Repository and development environment; configuration and secrets management.
- Database migrations and seed/demo data.
- Authentication and session handling.
- Multi-tenant organisation model and server-side authorisation.
- Application shell, navigation, error handling and audit logging foundation.
- Automated test, lint and formatting setup.

Exit gate: A user can sign in, access only an authorised organisation, and basic CI checks pass.

### Phase 1 — Core IT operations MVP (P0)

- Organisation and user management.
- Dashboard with device status, open alerts and open tickets.
- Asset/device inventory and manual device registration.
- Availability monitoring for enrolled devices.
- Basic server metrics via agent: CPU, memory, disk capacity/usage and agent last-seen.
- Alert lifecycle: create, list, view, acknowledge and resolve.
- IT support ticket lifecycle.
- Basic email notifications for critical alerts and ticket events, if a provider is configured.
- Basic audit trail for security-sensitive actions.

Exit gate: A pilot organisation can register assets, monitor a supported device, see an alert, create and resolve a ticket, and cannot access another organisation's records.

### Phase 2 — Pilot hardening (P1)

- Improved reporting and date-range filters.
- Alert rules and threshold configuration with safe defaults.
- Agent health diagnostics and reconnect/backfill behaviour.
- Maintenance windows and alert suppression during approved maintenance.
- CSV export for asset and ticket lists.
- Organisation onboarding and invitation workflow.
- Platform operational monitoring, backups and restore test.
- Security review and pilot feedback fixes.

Exit gate: Three pilot organisations can use the product under documented operating procedures.

### Phase 3 — Commercial expansion (P2; post-MVP)

- Subscription plans, billing and payment integration.
- Backup status monitoring integrations (read-only status first).
- SNMP monitoring for selected network devices.
- SMS/WhatsApp notifications.
- Advanced and scheduled customer reports; API integrations and webhooks.
- Internationalisation, currencies, regional hosting and localisation.
- Advanced security integrations under a separate threat model.

## 6. Functional requirements

### FR-001 Authentication and account access (P0)

- Users can sign in and sign out securely; password reset or equivalent recovery is available.
- Unauthenticated users cannot access protected routes or APIs.
- Use secure session defaults. Cookies, where used, must be HttpOnly, Secure in production and use an appropriate SameSite policy.
- Password-reset responses must not reveal whether an arbitrary email has an account.

**Acceptance criteria:** Valid user can sign in/out; invalid credentials are rejected generically; protected pages/APIs reject unauthenticated requests; automated tests cover success, failure and unauthorised access.

### FR-002 Organisations and tenant isolation (P0)

- A user can belong to one or more organisations.
- Organisation-owned records include organisation_id or an enforceable tenant-scoped parent relationship.
- Organisation Admin manages memberships only within their organisation.
- Platform Super Admin access is separate and audited; tenant access is server-authorised.

**Acceptance criteria:** A user in Organisation A cannot list/read/update/delete Organisation B records by changing an ID or request parameter. Negative tests cover devices, alerts, tickets and assets. Membership changes are audited.

### FR-003 Dashboard (P0)

- Show total registered/monitored devices; online, offline and unknown devices; active alerts by severity; open tickets by status; recent alert/ticket activity; and last data/agent update time.
- Production values must derive from persisted data, not hard-coded values.

**Acceptance criteria:** Counts reflect current organisation data and never include another tenant's records. Empty, loading and error states are implemented.

### FR-004 Asset and device inventory (P0)

- Authorised users can create, view, edit and archive an asset/device.
- Fields: name, asset type, hostname, optional IP, location, manufacturer/model, OS, serial/asset tag, notes, monitoring status and timestamps.
- Distinguish manually recorded assets from monitored devices. Search/filter by name, type, status and location.
- Prefer archive/soft-delete over hard deletion where operational history exists.

**Acceptance criteria:** Required fields are validated; duplicate device identity within an organisation is detected; archived assets leave active lists but remain available to authorised users where history is needed.

### FR-005 Availability monitoring (P0)

- Monitor only explicitly registered and authorised targets.
- Initial check may use server-side ICMP ping or TCP connection to a configured host/port; document the selected method.
- Do not permit arbitrary public-target scanning or unrestricted user-supplied network ranges.
- Store timestamped results and calculate Online, Offline or Unknown state.
- Use configurable intervals; handle packet loss, transient failures and timeouts without alert storms.

Proposed defaults, requiring approval: 60-second interval; 3-second timeout; Offline after 3 consecutive failures; Online after 2 consecutive successes; Unknown when data is stale or monitoring is unavailable.

**Acceptance criteria:** Reachable and deliberately unavailable test targets transition correctly. Monitoring-service outage is distinguishable from target outage. Checks are restricted to authorised registered targets.

### FR-006 Monitoring agent and server metrics (P0)

- Provide a lightweight agent for supported Windows and Linux systems. Linux-first may be proposed if cross-platform delivery delays MVP, but product-owner approval is required to defer Windows.
- Agent is explicitly installed by an authorised customer administrator and uses a unique, revocable credential.
- Agent initiates outbound HTTPS; no inbound listening port is required.
- Report agent version, device identity, hostname, OS, last-seen time, CPU, memory and disk capacity/usage.
- Send configurable heartbeat; queue a small bounded amount of data during temporary outages and retry with backoff.
- Do not collect file contents, user activity, keystrokes, browser history, passwords or unrelated personal data.
- Run with least privilege; document install, update, uninstall and credential revocation.

**Acceptance criteria:** Valid agent enrols and sends heartbeat/metrics; invalid, revoked and malformed credentials are rejected; platform shows last-seen/metrics; agent reconnects after simulated interruption. TLS validation remains enabled; credentials are not logged; agent accepts no remote commands.

### FR-007 Alerts and lifecycle (P0)

- Create alerts for offline transitions and approved MVP agent/metric conditions.
- Alert fields: organisation, device, type, severity, summary/details, first/last occurrence, status and timestamps.
- Statuses: Open, Acknowledged, Resolved. Record actor and time for acknowledgement/resolution.
- Deduplicate or update repeated occurrences where appropriate.

**Acceptance criteria:** Configured condition creates an alert visible only to the correct organisation. Authorised user can acknowledge/resolve; actor/time are recorded. Duplicate events follow documented rules.

### FR-008 IT support tickets (P0)

- Create tickets with subject, description, category, priority and optional linked asset/device.
- View organisation tickets; assign to eligible technicians.
- Statuses: New, In Progress, Waiting for Customer, Resolved, Closed.
- Add comments/updates and view history and timestamps.

**Acceptance criteria:** Required fields are validated; only authorised organisation members can view/update tickets; status and assignment changes are recorded; tickets can link to assets/devices.

### FR-009 Notifications (P0 basic email; provider-dependent)

- Send email for critical offline alerts and key ticket events when a provider is configured.
- Store delivery status/failure reason without logging secrets.
- Maintain in-app alerts even if email is unavailable.
- Notify on state transition/deduplicated alert, not every failed check. SMS/WhatsApp are out of MVP.

**Acceptance criteria:** Test email works in configured environment; provider failure does not lose in-app alert; notification attempts/outcomes are observable to authorised administrators.

### FR-010 Audit trail (P0 basic)

- Record sign-in/out where practical; user/membership changes; device/asset changes; alert acknowledgement/resolution; ticket assignment/status changes; agent enrolment/revocation; platform admin access to tenant data.
- Include actor, organisation context, action, target type/ID, timestamp and minimal metadata.
- Never log passwords, tokens, secrets or full sensitive payloads.

**Acceptance criteria:** Critical actions create audit records; ordinary tenant users cannot alter/delete them; records are appropriately tenant-scoped, with platform-level events handled separately.

## 7. Non-functional requirements

### NFR-001 Security

- Enforce server-side authorisation on every protected API; use least privilege.
- Validate/normalise inputs; use parameterised database access/ORM protections.
- Rate-limit authentication and telemetry endpoints.
- Address relevant OWASP Top 10 risks; use HTTPS in production.
- Store secrets in environment/secret management; never commit real secrets.
- Keep dependencies updated and scan for known vulnerabilities.
- Document incident response and credential revocation.

### NFR-002 Privacy and data minimisation

- Collect only information necessary for IT operations and clearly explain monitoring scope.
- Do not collect employee surveillance data.
- Define retention for telemetry, alerts, tickets and audit records before production.
- Provide customer data export/deletion procedures consistent with obligations.
- Review Nigerian data protection obligations and obtain legal advice before launch; review each international jurisdiction separately.

### NFR-003 Reliability and resilience

- Temporary agent/internet outage must not crash the platform.
- Background jobs tolerate retries and duplicate events; use bounded queues and retry backoff.
- Distinguish monitoring-service failure from target-device failure.
- Document and test database backup/restore before pilot production.

### NFR-004 Performance

- Initial target: typical dashboard/API read p95 under 2 seconds with up to 100 monitored devices in a pilot organisation under defined test conditions.
- Paginate device, alert and ticket lists; avoid unbounded queries and large telemetry payloads.
- Measure and revise targets using pilot evidence.

### NFR-005 Usability and accessibility

- Responsive web UI for desktop/tablet and usable mobile-browser layouts.
- Status and severity must not rely on colour alone.
- Provide loading, empty, success and error states.
- Use plain language, consistent date/time/severity formats and actionable validation.

### NFR-006 Maintainability and observability

- Use typed interfaces/schemas where supported; separate frontend, API/business logic, background jobs and agent.
- Use structured logs with correlation/request IDs and health/readiness endpoints.
- Include automated tests, developer setup documentation and architecture decisions.

## 8. Proposed technical architecture

| Layer | Recommendation |
| --- | --- |
| Frontend | Next.js + React + TypeScript |
| Backend API | Python + FastAPI |
| Database | PostgreSQL |
| Authentication | Supabase Auth or equivalent managed provider; no custom password storage without approval |
| Background jobs | Lightweight worker/queue appropriate to hosting; document selection |
| Monitoring agent | Python; Linux-first only if approved, Windows support planned |
| Charts | Maintained React charting library such as Recharts |
| Source control | GitHub |
| Deployment | Choose after documenting cost, data location, secrets, backups and operations |

Cloudflare may provide DNS/CDN/static assets, but is not by itself the complete hosting solution for a persistent Python API, database and background worker.

### Logical components

1. Web frontend
2. Backend API and authentication/authorisation layer
3. PostgreSQL database
4. Background monitoring scheduler/worker
5. Outbound-only monitoring agent
6. Email notification provider
7. Logging, metrics, backup and operational monitoring

### Architecture rules

- Tenant-owned tables include organisation_id or an enforceable tenant-scoped parent.
- Use database constraints and row-level security where supported, in addition to application-layer authorisation.
- Version API contracts; authenticate, rate-limit and validate telemetry ingestion.
- Do not run long monitoring tasks inside normal web request handlers.
- Never expose database credentials to the browser or agent secrets in frontend code.
- Store timestamps in UTC and render local time in the UI.
- Store money in integer minor units with currency codes when billing is introduced.

## 9. Initial data model

| Entity | Purpose | Important fields |
| --- | --- | --- |
| User/Profile | User identity | id, auth_provider_id, display_name, email |
| Organisation | Customer tenant | id, name, status, timezone, created_at |
| Membership | User-to-organisation role | id, organisation_id, user_id, role, status |
| Device/Asset | Inventory/endpoint | id, organisation_id, name, type, hostname, IP, OS, location, monitoring_status, archived_at |
| Agent | Installed monitoring agent | id, organisation_id, device_id, credential_hash/reference, version, last_seen_at, revoked_at |
| TelemetrySample | Time-series metrics | id, organisation_id, device_id, metric_type, value, unit, recorded_at |
| AvailabilityCheck | Reachability result | id, organisation_id, device_id, result, latency_ms, checked_at, method |
| Alert | Monitoring event | id, organisation_id, device_id, type, severity, status, summary, first_seen_at, last_seen_at |
| AlertEvent | Alert state history | id, alert_id, actor_user_id, action, created_at, metadata |
| Ticket | IT support request | id, organisation_id, ticket_number, subject, description, category, priority, status, assignee_user_id, linked_device_id |
| TicketComment | Ticket conversation | id, organisation_id, ticket_id, author_user_id, body, created_at |
| AuditLog | Security/operational audit | id, organisation_id nullable, actor_id, action, target_type, target_id, created_at, metadata |
| Notification | Delivery record | id, organisation_id, event_type, recipient, channel, status, attempted_at, error_summary |

Create and review an ERD before migrations. Do not store raw agent credentials; use secure hashes or a managed token mechanism with one-time display and revocation. Document telemetry retention and scaling before growing beyond pilot.

## 10. API and integration expectations

- Cover authentication/session integration; organisation and membership management; dashboard summary.
- Cover device/asset CRUD and archive; availability and telemetry history.
- Cover agent enrolment, heartbeat and telemetry ingestion.
- Cover alert list/detail/acknowledge/resolve.
- Cover ticket list/create/detail/update/comment/assign.
- Cover audit event retrieval for authorised roles.

- Use consistent JSON response/error formats; validate request bodies and query parameters.
- Paginate collections and return appropriate HTTP status codes.
- Enforce tenant scoping server-side and document endpoints with OpenAPI.
- Include request IDs in logs/errors; never return secrets or internal stack traces.

## 11. UI/UX requirements

Primary navigation: Overview; Devices; Alerts; Tickets; Assets; Users/Organisation settings (role-dependent).

1. Sign-in and account recovery
2. Organisation onboarding
3. Overview dashboard
4. Device list and device detail
5. Add/register device flow
6. Alerts list and alert detail
7. Ticket list, ticket detail and create ticket
8. Asset inventory and asset detail
9. User/membership management
10. Basic profile and organisation settings

- Professional, clear, restrained design consistent with Abidem Venture.
- Prioritise operational status and next action.
- Accessible status text/icons; colour is supplementary.
- Consistent date/time and severity formats.
- Avoid decorative charts that do not support a user decision.

## 12. AI coding agent implementation workflow

### Step 1 — Inspect and plan

- Inspect the existing repository before changing files; report framework, structure, dependencies and existing code.
- Identify conflicts between existing code and this PRD.
- Propose implementation plan, folder structure, architecture and ERD; ask before major changes.

### Step 2 — Build incrementally

1. Project scaffold, linting, formatting, tests and environment configuration.
2. Database schema, migrations and seed data.
3. Authentication and tenant isolation.
4. Organisation/user management.
5. Dashboard and device/asset inventory.
6. Availability monitoring service.
7. Monitoring agent and telemetry ingestion.
8. Alerts and lifecycle.
9. Ticket workflow.
10. Email notifications, audit trail, security hardening and documentation.

Do not start Phase 2 features until Phase 1 acceptance criteria pass.

### Step 3 — Quality gates for every increment

- Summary of implementation and files created/changed.
- Commands to run locally and migrations added.
- Automated tests run and results.
- Known limitations and unresolved decisions.
- Screenshots or short demonstration for UI work.

### Step 4 — Safe coding rules

- Never delete/overwrite user data without explicit approval; never run destructive production migrations.
- Never commit secrets or disable TLS verification.
- Never bypass authentication or tenant checks.
- Never add hidden telemetry, employee surveillance or arbitrary remote command execution.
- Do not silently replace a framework/service. Stop and ask if requirements conflict.

## 13. Testing and acceptance strategy

- Unit tests for business rules, validation and state transitions.
- API integration tests for authentication, tenant isolation and CRUD.
- Agent tests for enrolment, heartbeat, telemetry validation, revocation and retry.
- Monitoring tests using controlled reachable/unreachable targets.
- Alert tests for thresholds, deduplication and state transitions.
- Ticket tests for roles, assignment and status changes.
- Security tests for cross-tenant access, unauthorised requests, validation and rate limits.
- End-to-end tests for the primary customer workflow.

### MVP end-to-end acceptance scenario

1. Organisation Admin signs in and opens an organisation.
2. Admin registers a device and enrols an authorised agent on a test machine.
3. Agent reports heartbeat and supported metrics; dashboard displays device and latest state.
4. Test device becomes unreachable; monitoring records failures and creates an alert according to thresholds.
5. Admin sees and acknowledges the alert.
6. Admin creates a support ticket linked to the device and assigns it to a technician.
7. Technician updates and resolves the ticket.
8. Device recovers; monitoring state and alert lifecycle update appropriately.
9. A user from another organisation attempts to access the device, alert or ticket and is denied.
10. Relevant actions appear in the audit trail.

MVP is not accepted until this scenario is demonstrated and critical tests pass.

## 14. Deployment and operations

- Separate development, staging and production environments.
- Use managed secrets/environment variables and configure HTTPS.
- Configure database backups and perform a restore test.
- Configure application/worker health checks, log retention and error monitoring.
- Document deployment, rollback and recovery procedures.
- Create an admin runbook and customer onboarding guide.
- Define support contact and incident escalation process.

Do not onboard production customers until tenant isolation, credential revocation, backup restore and basic incident handling have been tested.

## 15. Open decisions requiring product-owner confirmation

| Decision | Required confirmation |
| --- | --- |
| Hosting provider and region | Select after comparing cost, data location, secrets and operations. |
| Authentication | Approve Supabase Auth or select an alternative. |
| Monitoring agent OS support | Confirm Linux-first pilot or Windows and Linux from day one. |
| Availability method | Confirm ICMP, TCP checks or both; some networks block ICMP. |
| Monitoring defaults | Approve proposed 60-second interval, 3-second timeout, 3 failures/2 successes. |
| Email provider | Select provider and approve cost. |
| Pilot segment | Confirm SMEs and private educational institutions. |
| Brand assets | Provide approved logo, colours, domain and product contact details. |
| Data retention | Approve retention periods for telemetry, alerts, tickets and audit logs. |
| Pricing | Validate packages; do not implement billing in MVP. |
| Support model | Confirm whether Abidem Venture staff, customer staff or both manage tickets. |
| Regulatory review | Confirm privacy notice, contracts and applicable data protection obligations before production. |

## 16. Definition of Done

- Requirements and acceptance criteria are met.
- Code is reviewed and formatted; relevant automated tests pass.
- Tenant isolation and permissions are verified where applicable.
- Errors and empty/loading states are handled.
- Documentation is updated and no secrets are committed.
- Feature is demonstrated in local or staging environment.
- Product owner accepts the result.

## 17. First instruction to the AI coding agent

DO NOT begin by generating the entire application.

1. Inspect the repository and report its current state.
2. Review this PRD and identify ambiguities or contradictions.
3. Propose architecture, folder structure, initial ERD and implementation milestones.
4. List open decisions that block implementation.
5. Recommend the smallest first development increment.

Wait for product-owner approval before major architectural commitments. Once approved, implement Phase 0 only, demonstrate it, and request review before proceeding.

---

**End of PRD — Abidem ICT Guardian MVP v1.0**
