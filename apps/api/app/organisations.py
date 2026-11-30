from fastapi import APIRouter, Depends, HTTPException, status
import psycopg

from app.auth import AuthContext, authenticate
from app.database import connect

organisation_router = APIRouter(prefix="/api/organisations", tags=["organisations"])


def require_membership(organisation_id: str, auth: AuthContext) -> dict[str, str]:
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    select o.id::text, o.name, o.slug, m.role::text
                    from public.organisations o
                    join public.memberships m on m.organisation_id = o.id
                    where o.id = %s::uuid
                      and m.user_id = %s::uuid
                      and m.active = true
                    """,
                    (organisation_id, auth.user_id),
                )
                row = cursor.fetchone()
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")

    if not row:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Organisation not found")

    return {"id": row[0], "name": row[1], "slug": row[2], "role": row[3]}


@organisation_router.get("/{organisation_id}")
def organisation_detail(
    organisation_id: str,
    auth: AuthContext = Depends(authenticate),
) -> dict[str, str]:
    return require_membership(organisation_id, auth)


@organisation_router.post("/{organisation_id}/audit/{action}")
def write_audit(
    organisation_id: str,
    action: str,
    auth: AuthContext = Depends(authenticate),
) -> dict[str, str]:
    require_membership(organisation_id, auth)
    if action not in {"sign_in", "sign_out", "membership_change"}:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid audit action")

    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    insert into public.audit_entries
                      (organisation_id, actor_user_id, action)
                    values (%s::uuid, %s::uuid, %s)
                    """,
                    (organisation_id, auth.user_id, action),
                )
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")

    return {"status": "recorded"}
