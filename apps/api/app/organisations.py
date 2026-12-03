import json
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
import psycopg

from app.auth import AuthContext, authenticate
from app.database import connect

organisation_router = APIRouter(prefix="/api/organisations", tags=["organisations"])


class OrganisationSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=200)
    timezone: str | None = Field(default=None, max_length=100)


class AddMembership(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: str
    role: Literal["owner", "admin", "operator", "viewer"]


class ChangeMembership(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["owner", "admin", "operator", "viewer"]


def require_mutation_role(organisation_id: str, auth: AuthContext) -> dict[str, str]:
    context = require_membership(organisation_id, auth)
    if context["role"] not in {"owner", "admin"}:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Organisation admin role required")
    return context


def record_audit(
    organisation_id: str,
    actor_user_id: str,
    action: str,
    target_type: str,
    target_id: str,
    metadata: dict[str, str] | None = None,
) -> None:
    payload = {"target_type": target_type, "target_id": target_id}
    if metadata:
        payload.update(metadata)
    with connect() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                insert into public.audit_entries
                  (organisation_id, actor_user_id, action, metadata)
                values (%s::uuid, %s::uuid, %s, %s::jsonb)
                """,
                (
                    organisation_id,
                    actor_user_id,
                    action,
                    json.dumps(payload),
                ),
            )


@organisation_router.get("/{organisation_id}/settings")
def organisation_settings(
    organisation_id: str,
    auth: AuthContext = Depends(authenticate),
) -> dict[str, str]:
    require_membership(organisation_id, auth)
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    select id::text, name, timezone
                    from public.organisations
                    where id = %s::uuid
                    """,
                    (organisation_id,),
                )
                row = cursor.fetchone()
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")
    if not row:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Organisation not found")
    return {"id": row[0], "name": row[1], "timezone": row[2]}


@organisation_router.patch("/{organisation_id}/settings")
def update_organisation_settings(
    organisation_id: str,
    payload: OrganisationSettings,
    auth: AuthContext = Depends(authenticate),
) -> dict[str, str]:
    require_mutation_role(organisation_id, auth)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No settings supplied")

    if "timezone" in updates:
        try:
            from zoneinfo import ZoneInfo
            ZoneInfo(updates["timezone"])
        except Exception:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Invalid timezone")

    set_clause = ", ".join(f"{field} = %s" for field in updates)
    values = [*updates.values(), organisation_id]
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    f"""
                    update public.organisations
                    set {set_clause}
                    where id = %s::uuid
                    """,
                    values,
                )
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")

    record_audit(
        organisation_id,
        auth.user_id,
        "organisation_updated",
        "organisation",
        organisation_id,
        updates,
    )
    return organisation_settings(organisation_id, auth)


@organisation_router.get("/{organisation_id}/members")
def organisation_members(
    organisation_id: str,
    auth: AuthContext = Depends(authenticate),
) -> list[dict[str, str | bool]]:
    require_membership(organisation_id, auth)
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    select m.id::text, m.user_id::text, coalesce(u.email, ''),
                           m.role::text, m.active
                    from public.memberships m
                    left join auth.users u on u.id = m.user_id
                    where m.organisation_id = %s::uuid
                    order by m.created_at, u.email
                    """,
                    (organisation_id,),
                )
                rows = cursor.fetchall()
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")
    return [
        {
            "id": row[0],
            "user_id": row[1],
            "email": row[2],
            "role": row[3],
            "active": row[4],
        }
        for row in rows
    ]


@organisation_router.post("/{organisation_id}/members")
def add_organisation_member(
    organisation_id: str,
    payload: AddMembership,
    auth: AuthContext = Depends(authenticate),
) -> dict[str, str | bool]:
    context = require_mutation_role(organisation_id, auth)
    if payload.role == "owner" and context["role"] != "owner":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only an owner can assign the owner role")
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    insert into public.memberships
                      (organisation_id, user_id, role, active)
                    values (%s::uuid, %s::uuid, %s, true)
                    returning id::text
                    """,
                    (organisation_id, payload.user_id, payload.role),
                )
                membership_id = cursor.fetchone()[0]
    except psycopg.errors.UniqueViolation:
        raise HTTPException(status.HTTP_409_CONFLICT, "Membership already exists")
    except psycopg.errors.ForeignKeyViolation:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")

    record_audit(
        organisation_id,
        auth.user_id,
        "membership_change",
        "membership",
        membership_id,
        {"user_id": payload.user_id, "role": payload.role},
    )
    return {"id": membership_id, "user_id": payload.user_id, "role": payload.role, "active": True}


@organisation_router.patch("/{organisation_id}/members/{membership_id}")
def change_organisation_member(
    organisation_id: str,
    membership_id: str,
    payload: ChangeMembership,
    auth: AuthContext = Depends(authenticate),
) -> dict[str, str | bool]:
    context = require_mutation_role(organisation_id, auth)
    if payload.role == "owner" and context["role"] != "owner":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only an owner can assign the owner role")
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    select user_id::text, role::text
                    from public.memberships
                    where id = %s::uuid and organisation_id = %s::uuid
                    """,
                    (membership_id, organisation_id),
                )
                membership = cursor.fetchone()
                if not membership:
                    raise HTTPException(status.HTTP_404_NOT_FOUND, "Membership not found")
                if membership[1] == "owner" and context["role"] != "owner":
                    raise HTTPException(status.HTTP_403_FORBIDDEN, "Owner membership cannot be changed")
                if membership[0] == auth.user_id and payload.role != membership[1]:
                    raise HTTPException(status.HTTP_403_FORBIDDEN, "A user cannot change their own role")
                cursor.execute(
                    """
                    update public.memberships
                    set role = %s
                    where id = %s::uuid and organisation_id = %s::uuid
                    """,
                    (payload.role, membership_id, organisation_id),
                )
    except HTTPException:
        raise
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")

    record_audit(
        organisation_id,
        auth.user_id,
        "membership_role_change",
        "membership",
        membership_id,
        {"user_id": membership[0], "role": payload.role},
    )
    return {"id": membership_id, "user_id": membership[0], "role": payload.role, "active": True}


@organisation_router.post("/{organisation_id}/members/{membership_id}/deactivate")
def deactivate_organisation_member(
    organisation_id: str,
    membership_id: str,
    auth: AuthContext = Depends(authenticate),
) -> dict[str, str | bool]:
    context = require_mutation_role(organisation_id, auth)
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    select user_id::text, role::text
                    from public.memberships
                    where id = %s::uuid and organisation_id = %s::uuid
                    """,
                    (membership_id, organisation_id),
                )
                membership = cursor.fetchone()
                if not membership:
                    raise HTTPException(status.HTTP_404_NOT_FOUND, "Membership not found")
                if membership[1] == "owner":
                    raise HTTPException(status.HTTP_403_FORBIDDEN, "Owner membership cannot be deactivated")
                if membership[0] == auth.user_id:
                    raise HTTPException(status.HTTP_403_FORBIDDEN, "A user cannot deactivate their own membership")
                cursor.execute(
                    """
                    update public.memberships
                    set active = false
                    where id = %s::uuid and organisation_id = %s::uuid
                    """,
                    (membership_id, organisation_id),
                )
    except HTTPException:
        raise
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")

    record_audit(
        organisation_id,
        auth.user_id,
        "membership_deactivated",
        "membership",
        membership_id,
        {"user_id": membership[0]},
    )
    return {"id": membership_id, "user_id": membership[0], "role": membership[1], "active": False}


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


@organisation_router.get("/{organisation_id}/audit")
def organisation_audit(
    organisation_id: str,
    auth: AuthContext = Depends(authenticate),
) -> list[dict[str, str]]:
    require_membership(organisation_id, auth)
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    select id::text, actor_user_id::text, action, metadata,
                           created_at
                    from public.audit_entries
                    where organisation_id = %s::uuid
                    order by created_at desc
                    limit 500
                    """,
                    (organisation_id,),
                )
                rows = cursor.fetchall()
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")
    return [
        {
            "id": row[0],
            "actor_user_id": row[1] if row[1] else "",
            "action": row[2],
            "metadata": json.dumps(row[3]),
            "created_at": row[4].isoformat(),
        }
        for row in rows
    ]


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
