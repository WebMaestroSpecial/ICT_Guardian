from fastapi import APIRouter, Depends, HTTPException, status
import psycopg

from app.auth import AuthContext, authenticate
from app.database import connect
from app.organisations import require_membership


dashboard_router = APIRouter(prefix="/api/organisations/{organisation_id}", tags=["dashboard"])


@dashboard_router.get("/dashboard")
def organisation_dashboard(
    organisation_id: str,
    auth: AuthContext = Depends(authenticate),
) -> dict:
    require_membership(organisation_id, auth)
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    select
                      (select count(*) from public.devices d
                       where d.organisation_id = %s::uuid and d.archived_at is null),
                      (select count(*) from public.devices d
                       where d.organisation_id = %s::uuid and d.archived_at is null
                         and d.monitoring_status = 'online'),
                      (select count(*) from public.devices d
                       where d.organisation_id = %s::uuid and d.archived_at is null
                         and d.monitoring_status = 'offline'),
                      (select count(*) from public.devices d
                       where d.organisation_id = %s::uuid and d.archived_at is null
                         and d.monitoring_status = 'unknown'),
                      (select count(*) from public.alerts a
                       where a.organisation_id = %s::uuid and a.status in ('open', 'acknowledged')),
                      (select count(*) from public.tickets t
                       where t.organisation_id = %s::uuid
                         and t.status in ('open', 'assigned', 'in_progress'))
                    """,
                    (organisation_id,) * 6,
                )
                row = cursor.fetchone()
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")

    return {
        "total_devices": row[0],
        "online_devices": row[1],
        "offline_devices": row[2],
        "unknown_devices": row[3],
        "active_alerts": row[4],
        "open_tickets": row[5],
    }
