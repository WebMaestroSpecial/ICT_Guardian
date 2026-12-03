# Abidem ICT Guardian - Implementation Sprint Plan

## Status

- Document type: Implementation roadmap
- Product: Abidem ICT Guardian
- PRD baseline: MVP v1.0
- Recommended sprint length: 2 weeks
- Recommended starting point: Phase 0, engineering foundation
- Repository state: Documentation and design assets only
- Sprint 1 approval: Approved by product owner on 2026-11-29
- Current status: Sprint 1 implementation and tenant-isolation exit gate complete
- Sprint 2 status: Implementation complete; local database/browser exit gate pending Docker Desktop availability
- Sprint 3-8 status: Local MVP implementation and synthetic end-to-end exit gates complete; production pilot gates remain operationally deferred

This plan follows the PRD rule that implementation is incremental and that each sprint exits through a demonstrated acceptance gate. Production hosting is deferred. Sprint 1 uses the approved local Supabase stack and can begin after the local development prerequisites are available.

## 1. Implementation Principles

1. Build tenant isolation before tenant-owned features.
2. Build the foundation before the monitoring and ticket workflows.
3. Complete one sprint exit gate before starting the next sprint.
4. Use synthetic data throughout development.
5. Never implement billing or later-phase features in a foundation sprint.
6. Test the whole user journey, not only isolated functions.
7. Keep the first implementation reversible and operationally understandable.
8. Do not start an agent or monitoring worker until protected ingestion and telemetry schemas are designed.

## 2. Sprint Assumptions

The following decisions were confirmed by the product owner on 2026-11-29:

| Decision | Planning assumption |
|---|---|
| Authentication | Supabase Auth, running locally |
| Frontend | Next.js, React and TypeScript |
| Backend | Python FastAPI |
| Database | PostgreSQL, local Supabase instance |
| Monitoring availability | TCP-first checks |
| Agent OS | Linux-first pilot |
| Monitoring defaults | 60-second interval, 3-second timeout, offline after 3 failures and online after 2 successes |
| Email | Basic implementation only after a provider is configured |
| Development hosting | Local-only |
| Production hosting | Deferred; provider and region not selected |
| Data retention | Short pilot defaults documented before production, subject to approval |

Monitoring, agent, email and retention assumptions remain unapproved and are outside Sprint 1 implementation scope.

### Current Blocker

The local Supabase stack requires Docker Desktop and WSL2. The current Windows environment has hardware virtualization disabled and the active session is not an administrator. Node.js and Python are also not installed. Do not start implementation or substitute hosted services until the product owner resolves the environment setup.

## 3. Sprint Sequence

| Sprint | Outcome | Gate |
|---|---|---|
| 0 | Decisions and technical setup | Architecture and choices approved |
| 1 | Secure foundation | A user can sign in and access only one authorised organisation |
| 2 | Organisation and device foundation | Organisations and devices can be managed with tenant isolation |
| 3 | Dashboard and asset inventory | Organisation overview and assets are usable |
| 4 | Agent and availability monitoring | Supported devices report or reachability changes state |
| 5 | Alerts and audit | Offline transitions create operational alerts safely |
| 6 | Ticket workflow | Tickets can be created, assigned and resolved |
| 7 | MVP integration and hardening | End-to-end pilot scenario passes |
| 8 | Pilot readiness | Deployment, backup, security and operations gates pass |

## 4. Sprint 0 - Product and Technical Decisions

### Duration

1 week, or until the required approvals are complete.

### Objective

Remove the architecture, infrastructure and security decisions that would materially change later implementation.

### Work

1. Approve authentication provider.
2. Approve hosting provider and region.
3. Approve availability method.
4. Approve monitoring defaults.
5. Approve Linux-first versus Windows and Linux agent scope.
6. Approve or defer email provider selection.
7. Approve initial telemetry, alert, ticket and audit retention periods.
8. Confirm pilot segment and support model.
9. Confirm approved brand assets and public-domain requirements.
10. Complete initial architecture, system-dependency and product-workflow diagrams.

### Acceptance Criteria

- Every high-risk open decision has an approved owner and result.
- The selected providers and regions are documented with cost and operational implications.
- The proposed architecture reflects the approved decisions.
- The ERD and migration boundaries are reviewed.
- No implementation is started before approval.

### Exit Gate

Product owner approves the Phase 0 architecture and the Sprint 1 scope.

## 5. Sprint 1 - Engineering and Authentication Foundation

### Objective

Create a reproducible project and prove that an authenticated user can access only an authorised organisation.

### Work

#### Repository

- Create the frontend application.
- Create the FastAPI application.
- Create the PostgreSQL migration setup.
- Add environment-variable examples.
- Add linting and formatting.
- Add unit, integration and end-to-end test tooling.
- Add health and readiness endpoints.
- Configure CI for lint, type checking and tests.

#### Authentication

- Integrate the approved authentication provider.
- Implement secure server-side sessions.
- Implement sign-in and sign-out.
- Implement account-recovery flow or equivalent.
- Reject generic invalid credential attempts.
- Ensure password recovery responses do not reveal account existence.

#### Organisation Context

- Implement organisation and membership models.
- Implement organisation roles.
- Implement organisation-context resolution.
- Implement server-side membership checks.
- Implement protected frontend routes.
- Implement protected API dependencies.

#### Audit Foundation

- Create the audit-log model.
- Record sign-in and sign-out where practical.
- Record organisation membership changes.
- Prevent ordinary users from modifying audit records.

#### Documentation

- Create setup instructions.
- Create environment-variable documentation.
- Create architecture and product-workflow diagrams.
- Create the initial PED.
- Document migration and rollback commands.

### Acceptance Criteria

- A valid user can sign in and sign out.
- Invalid credentials are rejected generically.
- Unauthenticated protected routes and APIs are rejected.
- An organisation user cannot resolve or access another organisation.
- Organisation membership determines available records.
- Protected API tests pass.
- Basic CI passes.
- No secret or customer data is committed.

### Exit Gate

Demonstrate in development:

1. Sign in to Organisation A.
2. Open authorised organisation data.
3. Change organisation or ID to Organisation B.
4. Receive 403 or 404 without disclosing whether Organisation B exists.
5. Review the relevant audit entry.

## 6. Sprint 2 - Organisation and Device Foundation

### Objective

Let Organisation Admin users manage organisations, users and the initial device inventory safely.

### Work

#### Organisation Management

- Organisation settings view.
- Organisation timezone.
- Membership list.
- Invite or add-member workflow after provider and invitation rules are approved.
- Role assignment.
- Membership deactivation.
- Membership and role-change audit entries.

#### User Management

- Organisation-scoped user list.
- Role validation.
- Technician and viewer views.
- Prevent privilege escalation.
- Prevent a user from changing another organisation.

#### Device and Asset Models

- Create device/asset migration.
- Required fields and validation.
- Organisation-scoped uniqueness.
- Add/register device flow.
- Device list and detail.
- Device edit.
- Archive instead of hard delete.
- Search and filter by name, type, status and location.

### Acceptance Criteria

- Organisation Admin can manage members in its organisation.
- A Technician or Viewer cannot perform an unsupported mutation.
- Duplicate identities are rejected within the organisation.
- Devices cannot be created under another organisation.
- Archived devices leave active lists but remain retrievable to authorised users.
- Cross-tenant CRUD negative tests pass.
- Membership and device changes are auditable.

### Exit Gate

An Organisation Admin can create and archive a synthetic organisation device, while users from another organisation receive a denied response.

## 7. Sprint 3 - Dashboard and Asset Inventory

### Objective

Provide a useful organisation overview and complete the inventory experience.

### Work

- Dashboard summary queries.
- Total, online, offline and unknown device counts.
- Active alerts by severity.
- Open tickets by status.
- Recent alert and ticket activity.
- Last-update timestamps.
- Loading, empty and error states.
- Asset list and detail.
- Inventory filters.
- Pagination.
- Responsive navigation and dashboard cards.
- Status text and icons alongside colour.

### Acceptance Criteria

- Every dashboard count derives from persisted organisation data.
- No dashboard value includes records from another organisation.
- Empty, loading and error states are visible and recoverable.
- Device counts correspond to defined states.
- Dashboard p95 reads are evaluated with up to 100 synthetic devices.
- The mobile and tablet layouts remain usable.

### Exit Gate

Demonstrate the dashboard with both populated and empty organisation states.

## 8. Sprint 4 - Availability and Agent Foundation

### Objective

Create an outbound monitoring pipeline that shows reachability and basic server metrics.

### Work

#### Worker and Scheduler

- Dedicated monitoring worker.
- Configurable monitoring interval.
- Explicit registered-target queue.
- Timeout and transient-failure handling.
- Retry and duplicate-result handling.
- Monitoring-service health state.

#### Availability

- Availability-check persistence.
- Online, offline and unknown state calculation.
- Controlled reachable and unavailable test targets.
- Consecutive-failure and consecutive-success thresholds.
- Ping or TCP implementation approved in Sprint 0.
- Prevent arbitrary public scanning or network ranges.

#### Agent

- Agent enrolment API.
- One-time credential display.
- Secure credential reference or hash.
- Credential revocation.
- Heartbeat endpoint.
- Telemetry endpoint.
- Version, hostname, OS and last-seen reporting.
- CPU, memory and disk metrics.
- Payload validation and size limits.
- Agent retry and bounded queue behaviour.

### Acceptance Criteria

- Valid agent enrolment succeeds.
- Invalid, revoked and malformed credentials are rejected.
- Heartbeat and metrics are tenant-scoped.
- Agent communication uses outbound HTTPS.
- TLS validation remains enabled.
- Credentials are never logged or returned after enrolment.
- Reachable test targets become or remain online.
- Unreachable test targets become offline after the configured threshold.
- Stale or unavailable monitoring is distinguishable from target outage.

### Exit Gate

Demonstrate a synthetic reachable target and a synthetic unreachable target in an isolated organisation.

## 9. Sprint 5 - Alerts and Audit Completion

### Objective

Implement stateful, deduplicated alerts and complete security-sensitive audit events.

### Work

- Offline alert creation.
- Severity and status models.
- Alert list and detail.
- Open and acknowledged state transitions.
- Resolution state transition.
- First/last occurrence fields.
- Actor and timestamp history.
- Deduplication for repeated occurrences.
- Alert recovery behaviour.
- Audit for alert actions.
- Audit for agent enrolment/revocation.
- Audit for device and organisation changes.
- Notification delivery records.

### Acceptance Criteria

- Offline transitions create only organisation-authorised alerts.
- Repeated failures update or deduplicate alerts.
- Authorised users can acknowledge and resolve alerts.
- Actor and timestamp are retained.
- Another organisation cannot see or mutate an alert.
- A monitoring-service failure cannot be mislabelled as target failure.
- Notification provider failure does not remove the in-app alert.
- Critical audit actions are recorded and read-protected.

### Exit Gate

Demonstrate alert open, acknowledge and resolve with a controlled target-state transition.

## 10. Sprint 6 - Ticket Workflow

### Objective

Provide the complete IT support ticket lifecycle.

### Work

- Ticket migration and validation.
- Ticket list and detail.
- Create ticket.
- Category and priority.
- Optional linked asset/device.
- Assignment to eligible organisation members.
- Ticket comments.
- Status transitions.
- Assignment and status audit events.
- Loading, empty and permission-denied states.
- Optional email notification after provider approval.

### Acceptance Criteria

- Only organisation members can view or mutate tickets.
- Required fields are validated.
- Tickets can link to assets/devices.
- Technicians can update and resolve assigned or permitted tickets.
- Status and assignment changes are audited.
- Comments retain author and timestamp.
- 100 percent of pilot tickets remain associated with the correct organisation.

### Exit Gate

Demonstrate create, assign, comment, transition and resolve in one organisation, with cross-tenant denial.

## 11. Sprint 7 - MVP Integration and Security Hardening

### Objective

Run the complete end-to-end MVP workflow and fix integration defects.

### Work

- End-to-end primary journey.
- Dashboard integration regression.
- Agent-to-monitoring-to-alert integration.
- Ticket-to-device integration.
- Cross-organisation security testing.
- API rate limiting.
- Input validation review.
- Dependency vulnerability review.
- Audit review.
- Error-state review.
- Public and private page SEO separation.
- Mobile and accessibility testing.
- Performance testing.

### Acceptance Criteria

- Organisation Admin can sign in.
- Admin can register a device.
- Agent reports metrics.
- Dashboard displays the device.
- Unreachable target creates an alert.
- Admin acknowledges the alert.
- Admin creates a linked ticket.
- Technician assigns or updates and resolves the ticket.
- Recovered target updates monitoring state.
- Another organisation cannot access the device, alert or ticket.
- Relevant actions appear in the audit trail.
- Critical automated tests pass.

### Exit Gate

Product owner observes the complete acceptance scenario in staging.

## 12. Sprint 8 - Pilot Readiness

### Objective

Make the MVP deployable and supportable for controlled pilot organisations.

### Work

- Production and staging environment setup.
- Managed secrets.
- HTTPS configuration.
- Database backup automation.
- Restore test.
- Deployment and rollback procedure.
- Worker and API health monitoring.
- Log retention and error monitoring.
- Credential revocation procedure.
- Incident-response runbook.
- Customer onboarding guide.
- Privacy notice and customer data procedures.
- Dependency and security check reports.
- Known-issue and future-improvement documentation.

### Acceptance Criteria

- Tenant isolation tests pass.
- Credential revocation is demonstrated.
- Database backup and restore are demonstrated.
- Deployment and rollback procedures are rehearsed.
- Staging and production configurations are documented.
- Operational health alerts are configured.
- No production secrets are committed.
- Known limitations are accepted by the product owner.

### Exit Gate

The MVP is approved for a limited pilot by Abidem Venture.

## 13. Deferred to After MVP

Do not schedule as Sprint 1-8 work:

- Subscription billing or payments.
- SMS or WhatsApp notifications.
- SNMP monitoring.
- Remote desktop or remote shell.
- Patch management.
- Backup execution or restoration.
- Vulnerability scanning.
- AI diagnosis or autonomous remediation.
- Advanced reports and scheduled exports.
- Public customer marketplace.
- Native mobile apps.
- Internationalisation and regional currencies.

## 14. Quality Gates by Sprint

Every sprint must pass before the next sprint starts:

1. Relevant acceptance criteria pass.
2. Added or changed behaviour has automated tests.
3. Tenant-isolation tests pass after any tenant-scoped change.
4. Lint and type checks pass.
5. API contracts and OpenAPI remain valid.
6. Loading, empty, success and error states are present.
7. No new secrets or sensitive payload logs are introduced.
8. Architecture diagrams are current.
9. PED entry is updated.
10. Known limitations are explicit.

## 15. PED and Diagram Updates

Maintain:

- `docs/product/PRODUCT_EVOLUTION.md`
- `docs/architecture/product-workflow.md`
- `docs/architecture/system-dependencies.md`

At the end of each sprint, append:

1. What changed and why.
2. Files and flows affected.
3. Features or decisions introduced.
4. Failures and fixes.
5. Assumptions clarified or reversed.
6. Technical debt and future refactors.
7. Verification performed.
8. Manual setup or migration required.
9. The next recommended step.

Update the architecture or workflow diagrams whenever data, integrations or deployment dependencies change.

## 16. Sprint Risks

| Risk | Mitigation |
|---|---|
| Authentication decision delayed | Complete no auth implementation until provider approval |
| Hosting choice inflates operations | Keep deployment stateless and document provider-specific work |
| ICMP blocked in customer networks | Use TCP-first availability checks and document limitations |
| Agent credential exposure | Use one-time credentials, secure hashes and immediate revocation |
| Alert storms | Deduplicate and update repeated occurrences |
| Telemetry volume growth | Bound payloads and define retention before pilot |
| Cross-tenant defects | Treat tenant tests as a sprint exit requirement |
| Scope expansion | Reject Phase 2 and 3 work until pilot acceptance |
| Incomplete recovery procedures | Rehearse backup, restore and rollback before production |

## 17. Recommended Next Action

Complete Sprint 0 decisions, especially authentication and hosting, then obtain approval for Sprint 1.

Sprint 1 should implement only the secure application foundation. It must stop at the tenant-isolation exit gate before organisation, device or monitoring implementation begins.
