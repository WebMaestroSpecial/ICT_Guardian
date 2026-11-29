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
