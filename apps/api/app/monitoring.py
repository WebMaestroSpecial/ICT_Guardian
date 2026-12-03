from datetime import datetime, timezone
from ipaddress import ip_address
import socket

from fastapi import APIRouter, Depends, HTTPException, status
import psycopg

from app.auth import AuthContext, authenticate
from app.database import connect
from app.organisations import record_audit, require_mutation_role, require_membership
from app.alerts import open_or_update_alert


monitoring_router = APIRouter(prefix="/api/organisations/{organisation_id}", tags=["monitoring"])


def tcp_reachable(host: str, port: int = 443, timeout: float = 3.0) -> tuple[bool, int | None, str | None]:
    host = host.split("/", 1)[0]
    ip_address(host)
    start = datetime.now(timezone.utc)
    try:
        with socket.create_connection((host, port), timeout=timeout):
            latency = int((datetime.now(timezone.utc) - start).total_seconds() * 1000)
            return True, latency, None
    except (OSError, ValueError) as error:
        return False, None, str(error)


@monitoring_router.post("/devices/{device_id}/check")
def check_device_availability(
    organisation_id: str,
    device_id: str,
    auth: AuthContext = Depends(authenticate),
) -> dict:
    require_mutation_role(organisation_id, auth)
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    select ip_address::text, name
                    from public.devices
                    where organisation_id = %s::uuid and id = %s::uuid
                      and archived_at is null
                    """,
                    (organisation_id, device_id),
                )
                device = cursor.fetchone()
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")
    if not device or not device[0]:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Registered device IP not found")

    reachable, latency, error = tcp_reachable(device[0])
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    select reachable
                    from public.availability_checks
                    where organisation_id = %s::uuid and device_id = %s::uuid
                    order by checked_at desc limit 1
                    """,
                    (organisation_id, device_id),
                )
                previous = cursor.fetchone()
                consecutive_failures = 0 if reachable else 1
                consecutive_successes = 1 if reachable else 0
                if previous:
                    cursor.execute(
                        """
                        select consecutive_failures, consecutive_successes
                        from public.availability_checks
                        where organisation_id = %s::uuid and device_id = %s::uuid
                        order by checked_at desc limit 1
                        """,
                        (organisation_id, device_id),
                    )
                    counts = cursor.fetchone()
                    if counts:
                        if reachable:
                            consecutive_successes = counts[1] + 1
                            consecutive_failures = 0
                        else:
                            consecutive_failures = counts[0] + 1
                            consecutive_successes = 0

                cursor.execute(
                    """
                    insert into public.availability_checks
                      (organisation_id, device_id, reachable, latency_ms, error,
                       consecutive_failures, consecutive_successes)
                    values (%s::uuid, %s::uuid, %s, %s, %s, %s, %s)
                    """,
                    (organisation_id, device_id, reachable, latency, error,
                     consecutive_failures, consecutive_successes),
                )
                monitoring_status = "unknown"
                if consecutive_failures >= 3:
                    monitoring_status = "offline"
                elif consecutive_successes >= 2:
                    monitoring_status = "online"
                cursor.execute(
                    """
                    update public.devices set monitoring_status = %s, updated_at = now()
                    where organisation_id = %s::uuid and id = %s::uuid
                    """,
                    (monitoring_status, organisation_id, device_id),
                )
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")

    if monitoring_status == "offline":
        open_or_update_alert(
            organisation_id,
            device_id,
            f"Device unavailable: {device[1]}",
            "critical",
            f"device-offline:{device_id}",
        )
    elif monitoring_status == "online":
        try:
            with connect() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        update public.alerts
                        set status = 'resolved', resolved_at = coalesce(resolved_at, now())
                        where organisation_id = %s::uuid
                          and dedupe_key = %s
                          and status in ('open', 'acknowledged')
                        """,
                        (organisation_id, f"device-offline:{device_id}"),
                    )
        except psycopg.Error:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")

    record_audit(
        organisation_id,
        auth.user_id,
        "availability_check",
        "device",
        device_id,
        {"reachable": str(reachable)},
    )
    return {
        "device_id": device_id,
        "reachable": reachable,
        "latency_ms": latency,
        "monitoring_status": monitoring_status,
    }
