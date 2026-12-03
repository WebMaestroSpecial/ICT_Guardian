# ICT Guardian Pilot Deployment and Operations Runbook

## Scope

This runbook covers local or controlled-pilot deployment only. Production hosting remains deferred.

## Pre-deployment checks

- Confirm HTTPS termination and managed secret storage.
- Confirm `SUPABASE_JWT_SECRET`, Supabase URL and PostgreSQL URL are supplied as secrets.
- Confirm database migrations are applied in order.
- Confirm backup and restore procedures are owned by an operator.
- Confirm only synthetic data is used in acceptance testing.

## Migration procedure

1. Take a PostgreSQL backup.
2. Apply migrations in timestamp order.
3. Run the API health and readiness endpoints.
4. Run tenant-isolation and Sprint 3-8 automated tests.
5. Verify organisation dashboard, alert and ticket flows.

## Rollback

Stop deployments before rolling back application code. Restore from the pre-migration backup only
when the migration is incompatible with the previous application version. Record the affected
organisation and migration in the incident log.

## Agent operations

- Enrol agents only for an active organisation device.
- Send credentials to the operator once; revoke and rotate credentials if exposed.
- Treat agent heartbeat and telemetry as tenant-scoped outbound data.
- Never place agent credentials in application logs or browser storage.

## Monitoring operations

- TCP checks are limited to registered device IP addresses.
- Offline requires three consecutive failures.
- Online requires two consecutive successes.
- Monitoring-service failures must remain distinguishable from target outages.

## Backup and restore

Before a pilot, configure a scheduled PostgreSQL backup, an encrypted retention location and a tested
restore procedure. Restore into an isolated environment and verify:

- Organisation memberships
- Devices
- Alerts
- Tickets
- Audit entries

## Incident response

- Revoke compromised agent credentials.
- Capture request correlation and audit entries without credentials or private telemetry.
- Preserve database backups before destructive remediation.
- Rotate database and auth secrets if exposure is confirmed.
