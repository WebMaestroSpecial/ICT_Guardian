from typing import Literal
from ipaddress import ip_address

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
import psycopg

from app.auth import AuthContext, authenticate
from app.database import connect
from app.organisations import record_audit, require_mutation_role, require_membership


device_router = APIRouter(prefix="/api/organisations/{organisation_id}/devices", tags=["devices"])


class DeviceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=200)
    asset_type: str = Field(min_length=1, max_length=100)
    hostname: str | None = Field(default=None, max_length=253)
    ip_address: str | None = Field(default=None, max_length=45)
    location: str | None = Field(default=None, max_length=200)
    manufacturer: str | None = Field(default=None, max_length=200)
    model: str | None = Field(default=None, max_length=200)
    operating_system: str | None = Field(default=None, max_length=200)
    serial_number: str | None = Field(default=None, max_length=200)
    asset_tag: str | None = Field(default=None, max_length=200)
    notes: str | None = Field(default=None, max_length=5000)
    monitoring_status: Literal["unknown", "online", "offline"] = "unknown"

    @field_validator("name", "asset_type")
    @classmethod
    def required_text_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be blank")
        return value

    @field_validator("ip_address")
    @classmethod
    def valid_ip_address(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        try:
            return str(ip_address(value))
        except ValueError as error:
            raise ValueError("invalid IP address") from error


class DeviceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=200)
    asset_type: str | None = Field(default=None, min_length=1, max_length=100)
    hostname: str | None = Field(default=None, max_length=253)
    ip_address: str | None = Field(default=None, max_length=45)
    location: str | None = Field(default=None, max_length=200)
    manufacturer: str | None = Field(default=None, max_length=200)
    model: str | None = Field(default=None, max_length=200)
    operating_system: str | None = Field(default=None, max_length=200)
    serial_number: str | None = Field(default=None, max_length=200)
    asset_tag: str | None = Field(default=None, max_length=200)
    notes: str | None = Field(default=None, max_length=5000)
    monitoring_status: Literal["unknown", "online", "offline"] | None = None

    @field_validator("name", "asset_type")
    @classmethod
    def optional_text_not_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("must not be blank")
        return value

    @field_validator("ip_address")
    @classmethod
    def valid_ip_address(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        try:
            return str(ip_address(value))
        except ValueError as error:
            raise ValueError("invalid IP address") from error


DEVICE_COLUMNS = """
    id::text, name, asset_type, hostname, ip_address::text, location,
    manufacturer, model, operating_system, serial_number, asset_tag, notes,
    monitoring_status::text, archived_at, created_at, updated_at
"""


def serialise_device(row: tuple) -> dict:
    return {
        "id": row[0],
        "name": row[1],
        "asset_type": row[2],
        "hostname": row[3],
        "ip_address": row[4],
        "location": row[5],
        "manufacturer": row[6],
        "model": row[7],
        "operating_system": row[8],
        "serial_number": row[9],
        "asset_tag": row[10],
        "notes": row[11],
        "monitoring_status": row[12],
        "archived_at": row[13].isoformat() if row[13] else None,
        "created_at": row[14].isoformat(),
        "updated_at": row[15].isoformat(),
    }


@device_router.get("")
def list_devices(
    organisation_id: str,
    include_archived: bool = False,
    search: str | None = None,
    asset_type: str | None = None,
    monitoring_status: Literal["unknown", "online", "offline"] | None = None,
    location: str | None = None,
    auth: AuthContext = Depends(authenticate),
) -> list[dict]:
    require_membership(organisation_id, auth)
    conditions = ["organisation_id = %s::uuid"]
    values: list[str] = [organisation_id]
    if not include_archived:
        conditions.append("archived_at is null")
    if search:
        conditions.append("(name ilike %s or hostname ilike %s or asset_tag ilike %s or serial_number ilike %s)")
        pattern = f"%{search.strip()}%"
        values.extend([pattern, pattern, pattern, pattern])
    if asset_type:
        conditions.append("asset_type = %s")
        values.append(asset_type)
    if monitoring_status:
        conditions.append("monitoring_status = %s")
        values.append(monitoring_status)
    if location:
        conditions.append("location ilike %s")
        values.append(f"%{location.strip()}%")

    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    f"""
                    select {DEVICE_COLUMNS}
                    from public.devices
                    where {" and ".join(conditions)}
                    order by archived_at nulls first, name, id
                    """,
                    values,
                )
                rows = cursor.fetchall()
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")
    return [serialise_device(row) for row in rows]


@device_router.post("")
def create_device(
    organisation_id: str,
    payload: DeviceCreate,
    auth: AuthContext = Depends(authenticate),
) -> dict:
    require_mutation_role(organisation_id, auth)
    values = {
        key: value.strip() if isinstance(value, str) and value is not None else value
        for key, value in payload.model_dump().items()
    }
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    insert into public.devices
                      (organisation_id, name, asset_type, hostname, ip_address, location,
                       manufacturer, model, operating_system, serial_number, asset_tag,
                       notes, monitoring_status)
                    values
                      (%s::uuid, %s, %s, %s, %s::inet, %s, %s, %s, %s, %s, %s, %s, %s)
                    returning id::text
                    """,
                    (
                        organisation_id,
                        values["name"],
                        values["asset_type"],
                        values["hostname"],
                        values["ip_address"],
                        values["location"],
                        values["manufacturer"],
                        values["model"],
                        values["operating_system"],
                        values["serial_number"],
                        values["asset_tag"],
                        values["notes"],
                        values["monitoring_status"],
                    ),
                )
                device_id = cursor.fetchone()[0]
    except psycopg.errors.UniqueViolation:
        raise HTTPException(status.HTTP_409_CONFLICT, "A device identity already exists in this organisation")
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")

    record_audit(
        organisation_id,
        auth.user_id,
        "device_created",
        "device",
        device_id,
        {"name": values["name"]},
    )
    return get_device(organisation_id, device_id, auth)


@device_router.get("/{device_id}")
def get_device(
    organisation_id: str,
    device_id: str,
    auth: AuthContext = Depends(authenticate),
) -> dict:
    require_membership(organisation_id, auth)
    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    f"""
                    select {DEVICE_COLUMNS}
                    from public.devices
                    where organisation_id = %s::uuid and id = %s::uuid
                    """,
                    (organisation_id, device_id),
                )
                row = cursor.fetchone()
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")
    if not row:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Device not found")
    return serialise_device(row)


@device_router.patch("/{device_id}")
def update_device(
    organisation_id: str,
    device_id: str,
    payload: DeviceUpdate,
    auth: AuthContext = Depends(authenticate),
) -> dict:
    require_mutation_role(organisation_id, auth)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No device fields supplied")
    values = {
        key: value.strip() if isinstance(value, str) and value is not None else value
        for key, value in updates.items()
    }

    try:
        with connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "select id::text from public.devices where organisation_id = %s::uuid and id = %s::uuid",
                    (organisation_id, device_id),
                )
                if not cursor.fetchone():
                    raise HTTPException(status.HTTP_404_NOT_FOUND, "Device not found")

                set_parts = []
                sql_values = []
                for field, value in values.items():
                    if field == "ip_address":
                        set_parts.append("ip_address = %s::inet")
                    else:
                        set_parts.append(f"{field} = %s")
                    sql_values.append(value)
                set_parts.append("updated_at = now()")
                sql_values.extend([organisation_id, device_id])
                cursor.execute(
                    f"""
                    update public.devices
                    set {", ".join(set_parts)}
                    where organisation_id = %s::uuid and id = %s::uuid
                    """,
                    sql_values,
                )
    except HTTPException:
        raise
    except psycopg.errors.UniqueViolation:
        raise HTTPException(status.HTTP_409_CONFLICT, "A device identity already exists in this organisation")
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")

    record_audit(
        organisation_id,
        auth.user_id,
        "device_updated",
        "device",
        device_id,
        {"fields": ",".join(sorted(values))},
    )
    return get_device(organisation_id, device_id, auth)


@device_router.post("/{device_id}/archive")
def archive_device(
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
                    update public.devices
                    set archived_at = coalesce(archived_at, now()), updated_at = now()
                    where organisation_id = %s::uuid
                      and id = %s::uuid
                      and archived_at is null
                    returning id::text
                    """,
                    (organisation_id, device_id),
                )
                row = cursor.fetchone()
    except psycopg.Error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Service unavailable")
    if not row:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Device not found or already archived")

    record_audit(
        organisation_id,
        auth.user_id,
        "device_archived",
        "device",
        device_id,
        {},
    )
    return get_device(organisation_id, device_id, auth)
