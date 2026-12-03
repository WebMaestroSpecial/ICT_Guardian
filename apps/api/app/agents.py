import hashlib
import secrets
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
import psycopg

from app.auth import AuthContext, authenticate
from app.database import connect
from app.organisations import record_audit, require_mutation_role


agents_router = APIRouter(prefix="/api/organisations/{organisation_id}", tags=["agents"])


class EnrolAgent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    device_id: str
    name: str | None = Field(default=None, max_length=200)

    @field_validator("device_id")
    @classmethod
    def device_id_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("device_id must not be blank")
        return value


class Heartbeat(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hostname: str | None = Field(default=None, max_length=253)
    operating_system: str | None = Field(default=None, max_length=200)
    version: str | None = Field(default=None, max_length=100)


class Telemetry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cpu_percent: float | None = Field(default=None, ge=0, le=100)
    memory_percent: float | None = Field(default=None, ge=0, le=100)
    disk_percent: float | None = Field(default=None, ge=0, le=100)
    metrics: dict = Field(default_factory=dict)

    @field_validator("metrics")
    @classmethod
    def bounded_metrics(cls, value: dict) -> dict:
        if len(str(value).encode("utf-8")) > 16384:
            raise ValueError("metrics payload too large")
        return value


def credential_hash(credential: str) -> str:
    return hashlib.sha256(credential.encode("utf-8")).hexdigest()


@agents_router.post("/agents/enrol")
def enrol_agent(
    organisation_id: str,
    payload: EnrolAgent,
    auth: AuthContext = Depends(authenticate),
) -> dict:
    require_mutation_role(organisation_id, auth)
    credential = secrets.token_urlsafe(32)
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    select id::text from public.devices
                    where organisation_id = %s::uuid and id = %s::uuid
                      and archived_at is null
                    """,
                    (organisation_id, payload.device_id),
                )
                if not cursor.fetchone():
                    raise HTTPException(status.HTTP_404_NOT_FOUND, "Device not found")
                cursor.execute(
                    """
                    insert into public.agent_enrolments
                      (organisation_id, device_id, credential_hash, name)
                    values (%s::uuid, %s::uuid, %s, %s)
                    returning id::text
                    """,
                    (organisation_id, payload.device_id, credential_hash(credential), payload.name),
                )
                enrolment_id = cursor.fetchone()[0]
    except HTTPException:
        raise
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")

    record_audit(
        organisation_id,
        auth.user_id,
        "agent_enrolment",
        "agent",
        enrolment_id,
        {"device_id": payload.device_id},
    )
    return {"id": enrolment_id, "credential": credential}


def resolve_agent(
    organisation_id: str,
    credential: str | None,
) -> tuple[str, str] | None:
    if not credential:
        return None
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    select id::text, device_id::text
                    from public.agent_enrolments
                    where organisation_id = %s::uuid
                      and credential_hash = %s
                      and revoked_at is null
                    """,
                    (organisation_id, credential_hash(credential)),
                )
                row = cursor.fetchone()
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")
    return (row[0], row[1]) if row else None


@agents_router.post("/agents/{agent_id}/revoke")
def revoke_agent(
    organisation_id: str,
    agent_id: str,
    auth: AuthContext = Depends(authenticate),
) -> dict:
    require_mutation_role(organisation_id, auth)
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    update public.agent_enrolments
                    set revoked_at = coalesce(revoked_at, now())
                    where organisation_id = %s::uuid and id = %s::uuid
                      and revoked_at is null
                    returning id::text
                    """,
                    (organisation_id, agent_id),
                )
                row = cursor.fetchone()
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")
    if not row:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Agent not found or already revoked")

    record_audit(
        organisation_id,
        auth.user_id,
        "agent_revoked",
        "agent",
        agent_id,
        {},
    )
    return {"id": agent_id, "revoked": True}


@agents_router.post("/agents/heartbeat")
def agent_heartbeat(
    organisation_id: str,
    payload: Heartbeat,
    x_agent_credential: str | None = Header(default=None),
) -> dict:
    agent = resolve_agent(organisation_id, x_agent_credential)
    if not agent:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid agent credential")
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    update public.agent_enrolments
                    set hostname = coalesce(%s, hostname),
                        operating_system = coalesce(%s, operating_system),
                        version = coalesce(%s, version),
                        last_seen_at = now()
                    where organisation_id = %s::uuid and id = %s::uuid
                    """,
                    (payload.hostname, payload.operating_system, payload.version,
                     organisation_id, agent[0]),
                )
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")
    return {"status": "ok", "last_seen": "now"}


@agents_router.post("/agents/telemetry")
def agent_telemetry(
    organisation_id: str,
    payload: Telemetry,
    x_agent_credential: str | None = Header(default=None),
) -> dict:
    agent = resolve_agent(organisation_id, x_agent_credential)
    if not agent:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid agent credential")
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    insert into public.telemetry_samples
                      (organisation_id, device_id, agent_enrolment_id,
                       cpu_percent, memory_percent, disk_percent, metrics)
                    values (%s::uuid, %s::uuid, %s::uuid, %s, %s, %s, %s::jsonb)
                    """,
                    (organisation_id, agent[1], agent[0],
                     payload.cpu_percent, payload.memory_percent, payload.disk_percent,
                     __import__("json").dumps(payload.metrics)),
                )
                cursor.execute(
                    """
                    update public.agent_enrolments set last_seen_at = now()
                    where organisation_id = %s::uuid and id = %s::uuid
                    """,
                    (organisation_id, agent[0]),
                )
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")
    return {"status": "recorded"}
