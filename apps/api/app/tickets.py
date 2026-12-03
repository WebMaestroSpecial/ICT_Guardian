from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
import psycopg

from app.auth import AuthContext, authenticate
from app.database import connect
from app.organisations import record_audit, require_membership


tickets_router = APIRouter(prefix="/api/organisations/{organisation_id}/tickets", tags=["tickets"])


class TicketCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    category: str = Field(min_length=1, max_length=100)
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    device_id: str | None = None


class TicketUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["open", "assigned", "in_progress", "resolved", "closed"] | None = None
    assignee_id: str | None = None


class TicketCommentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    body: str = Field(min_length=1, max_length=10000)


@tickets_router.get("")
def list_tickets(
    organisation_id: str,
    ticket_status: Literal["open", "assigned", "in_progress", "resolved", "closed"] | None = None,
    auth: AuthContext = Depends(authenticate),
) -> list[dict]:
    require_membership(organisation_id, auth)
    conditions = ["organisation_id = %s::uuid"]
    values: list[str] = [organisation_id]
    if ticket_status:
        conditions.append("status = %s")
        values.append(ticket_status)
    try:
        with connect() as cursor_conn:
            with cursor_conn.cursor() as cursor:
                cursor.execute(
                    f"""
                    select id::text, title, description, category, priority::text, status::text,
                           device_id::text, requester_id::text, assignee_id::text,
                           created_at, updated_at, resolved_at
                    from public.tickets
                    where {" and ".join(conditions)}
                    order by updated_at desc
                    """,
                    values,
                )
                rows = cursor.fetchall()
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")
    return [
        {
            "id": row[0], "title": row[1], "description": row[2], "category": row[3],
            "priority": row[4], "status": row[5], "device_id": row[6],
            "requester_id": row[7], "assignee_id": row[8],
            "created_at": row[9].isoformat(), "updated_at": row[10].isoformat(),
            "resolved_at": row[11].isoformat() if row[11] else None,
        }
        for row in rows
    ]


@tickets_router.post("")
def create_ticket(
    organisation_id: str,
    payload: TicketCreate,
    auth: AuthContext = Depends(authenticate),
) -> dict:
    require_membership(organisation_id, auth)
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                if payload.device_id:
                    cursor.execute(
                        "select id from public.devices where organisation_id = %s::uuid and id = %s::uuid",
                        (organisation_id, payload.device_id),
                    )
                    if not cursor.fetchone():
                        raise HTTPException(status.HTTP_404_NOT_FOUND, "Linked device not found")
                cursor.execute(
                    """
                    insert into public.tickets
                      (organisation_id, title, description, category, priority,
                       device_id, requester_id)
                    values (%s::uuid, %s, %s, %s, %s, %s::uuid, %s::uuid)
                    returning id::text
                    """,
                    (organisation_id, payload.title.strip(), payload.description,
                     payload.category.strip(), payload.priority,
                     payload.device_id, auth.user_id),
                )
                ticket_id = cursor.fetchone()[0]
    except HTTPException:
        raise
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")
    record_audit(organisation_id, auth.user_id, "ticket_created", "ticket", ticket_id, {})
    return {"id": ticket_id, "status": "open"}


@tickets_router.patch("/{ticket_id}")
def update_ticket(
    organisation_id: str,
    ticket_id: str,
    payload: TicketUpdate,
    auth: AuthContext = Depends(authenticate),
) -> dict:
    membership = require_membership(organisation_id, auth)
    if payload.status is None and payload.assignee_id is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No ticket fields supplied")
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    select id::text, assignee_id::text
                    from public.tickets
                    where organisation_id = %s::uuid and id = %s::uuid
                    """,
                    (organisation_id, ticket_id),
                )
                ticket = cursor.fetchone()
                if not ticket:
                    raise HTTPException(status.HTTP_404_NOT_FOUND, "Ticket not found")
                can_manage = membership["role"] in {"owner", "admin"}
                if not can_manage and ticket[1] != auth.user_id:
                    raise HTTPException(status.HTTP_403_FORBIDDEN, "Ticket is not assigned to this technician")
                if payload.assignee_id:
                    if not can_manage:
                        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only organisation admins can assign tickets")
                    cursor.execute(
                        """
                        select 1 from public.memberships
                        where organisation_id = %s::uuid and user_id = %s::uuid
                          and active and role in ('owner', 'admin', 'operator')
                        """,
                        (organisation_id, payload.assignee_id),
                    )
                    if not cursor.fetchone():
                        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Assignee is not an eligible member")
                set_parts = ["updated_at = now()"]
                values = []
                if payload.status:
                    set_parts.append("status = %s")
                    values.append(payload.status)
                    if payload.status in {"resolved", "closed"}:
                        set_parts.append("resolved_at = coalesce(resolved_at, now())")
                if payload.assignee_id:
                    set_parts.append("assignee_id = %s::uuid")
                    values.append(payload.assignee_id)
                    if payload.status is None:
                        set_parts.append("status = 'assigned'")
                values.extend([organisation_id, ticket_id])
                cursor.execute(
                    f"""
                    update public.tickets set {", ".join(set_parts)}
                    where organisation_id = %s::uuid and id = %s::uuid
                    """,
                    values,
                )
    except HTTPException:
        raise
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")
    record_audit(organisation_id, auth.user_id, "ticket_updated", "ticket", ticket_id, {})
    return {"id": ticket_id, "status": payload.status or "assigned"}


@tickets_router.post("/{ticket_id}/comments")
def add_ticket_comment(
    organisation_id: str,
    ticket_id: str,
    payload: TicketCommentCreate,
    auth: AuthContext = Depends(authenticate),
) -> dict:
    require_membership(organisation_id, auth)
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "select id from public.tickets where organisation_id = %s::uuid and id = %s::uuid",
                    (organisation_id, ticket_id),
                )
                if not cursor.fetchone():
                    raise HTTPException(status.HTTP_404_NOT_FOUND, "Ticket not found")
                cursor.execute(
                    """
                    insert into public.ticket_comments
                      (organisation_id, ticket_id, author_id, body)
                    values (%s::uuid, %s::uuid, %s::uuid, %s)
                    returning id::text
                    """,
                    (organisation_id, ticket_id, auth.user_id, payload.body.strip()),
                )
                comment_id = cursor.fetchone()[0]
                cursor.execute(
                    "update public.tickets set updated_at = now() where organisation_id = %s::uuid and id = %s::uuid",
                    (organisation_id, ticket_id),
                )
    except HTTPException:
        raise
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")
    record_audit(organisation_id, auth.user_id, "ticket_comment_added", "ticket", ticket_id, {})
    return {"id": comment_id}


@tickets_router.get("/{ticket_id}/comments")
def list_ticket_comments(
    organisation_id: str,
    ticket_id: str,
    auth: AuthContext = Depends(authenticate),
) -> list[dict]:
    require_membership(organisation_id, auth)
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    select c.id::text, c.author_id::text, c.body, c.created_at
                    from public.ticket_comments c
                    join public.tickets t on t.id = c.ticket_id
                    where c.organisation_id = %s::uuid
                      and c.ticket_id = %s::uuid
                      and t.organisation_id = %s::uuid
                    order by c.created_at
                    """,
                    (organisation_id, ticket_id, organisation_id),
                )
                rows = cursor.fetchall()
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")
    return [
        {
            "id": row[0],
            "author_id": row[1],
            "body": row[2],
            "created_at": row[3].isoformat(),
        }
        for row in rows
    ]
