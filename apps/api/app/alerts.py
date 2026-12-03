from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
import psycopg

from app.auth import AuthContext, authenticate
from app.database import connect
from app.organisations import record_audit, require_mutation_role, require_membership


alerts_router = APIRouter(prefix="/api/organisations/{organisation_id}/alerts", tags=["alerts"])


class AlertTransition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    note: str | None = Field(default=None, max_length=2000)


@alerts_router.get("")
def list_alerts(
    organisation_id: str,
    alert_status: Literal["open", "acknowledged", "resolved"] | None = None,
    auth: AuthContext = Depends(authenticate),
) -> list[dict]:
    require_membership(organisation_id, auth)
    conditions = ["organisation_id = %s::uuid"]
    values: list[str] = [organisation_id]
    if alert_status:
        conditions.append("status = %s")
        values.append(alert_status)
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    f"""
                    select id::text, device_id::text, title, severity::text, status::text,
                           dedupe_key, first_occurrence_at, last_occurrence_at,
                           acknowledged_at, resolved_at
                    from public.alerts
                    where {" and ".join(conditions)}
                    order by last_occurrence_at desc
                    """,
                    values,
                )
                rows = cursor.fetchall()
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")
    return [
        {
            "id": row[0], "device_id": row[1], "title": row[2],
            "severity": row[3], "status": row[4], "dedupe_key": row[5],
            "first_occurrence_at": row[6].isoformat(),
            "last_occurrence_at": row[7].isoformat(),
            "acknowledged_at": row[8].isoformat() if row[8] else None,
            "resolved_at": row[9].isoformat() if row[9] else None,
        }
        for row in rows
    ]


def open_or_update_alert(
    organisation_id: str,
    device_id: str,
    title: str,
    severity: str,
    dedupe_key: str,
) -> str:
    with connect() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                insert into public.alerts
                  (organisation_id, device_id, title, severity, dedupe_key, status)
                values (%s::uuid, %s::uuid, %s, %s::public.alert_severity, %s, 'open')
                on conflict (organisation_id, dedupe_key) do update
                set last_occurrence_at = now(), status =
                  case
                    when public.alerts.status = 'resolved' then 'open'
                    else public.alerts.status
                  end
                returning id::text
                """,
                (organisation_id, device_id, title, severity, dedupe_key),
            )
            alert_id = cursor.fetchone()[0]
            cursor.execute(
                """
                insert into public.alert_events
                  (organisation_id, alert_id, action)
                values (%s::uuid, %s::uuid, 'occurrence')
                """,
                (organisation_id, alert_id),
            )
    return alert_id


@alerts_router.post("/{alert_id}/acknowledge")
def acknowledge_alert(
    organisation_id: str,
    alert_id: str,
    payload: AlertTransition,
    auth: AuthContext = Depends(authenticate),
) -> dict:
    require_mutation_role(organisation_id, auth)
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    update public.alerts
                    set status = 'acknowledged', acknowledged_at = now(),
                        acknowledged_by = %s::uuid
                    where organisation_id = %s::uuid and id = %s::uuid
                      and status = 'open'
                    returning id::text
                    """,
                    (auth.user_id, organisation_id, alert_id),
                )
                row = cursor.fetchone()
                if row:
                    cursor.execute(
                        """
                        insert into public.alert_events
                          (organisation_id, alert_id, actor_user_id, action, metadata)
                        values (%s::uuid, %s::uuid, %s::uuid, 'acknowledged', %s::jsonb)
                        """,
                        (organisation_id, alert_id, auth.user_id,
                         __import__("json").dumps({"note": payload.note})),
                    )
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")
    if not row:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Open alert not found")
    record_audit(organisation_id, auth.user_id, "alert_acknowledged", "alert", alert_id, {})
    return {"id": alert_id, "status": "acknowledged"}


@alerts_router.post("/{alert_id}/resolve")
def resolve_alert(
    organisation_id: str,
    alert_id: str,
    payload: AlertTransition,
    auth: AuthContext = Depends(authenticate),
) -> dict:
    require_mutation_role(organisation_id, auth)
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    update public.alerts
                    set status = 'resolved', resolved_at = now(), resolved_by = %s::uuid
                    where organisation_id = %s::uuid and id = %s::uuid
                      and status in ('open', 'acknowledged')
                    returning id::text
                    """,
                    (auth.user_id, organisation_id, alert_id),
                )
                row = cursor.fetchone()
                if row:
                    cursor.execute(
                        """
                        insert into public.alert_events
                          (organisation_id, alert_id, actor_user_id, action, metadata)
                        values (%s::uuid, %s::uuid, %s::uuid, 'resolved', %s::jsonb)
                        """,
                        (organisation_id, alert_id, auth.user_id,
                         __import__("json").dumps({"note": payload.note})),
                    )
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")
    if not row:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Active alert not found")
    record_audit(organisation_id, auth.user_id, "alert_resolved", "alert", alert_id, {})
    return {"id": alert_id, "status": "resolved"}
