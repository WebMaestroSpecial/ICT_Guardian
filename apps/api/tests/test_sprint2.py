import pytest
from fastapi import HTTPException

from app.auth import AuthContext
from app.organisations import require_mutation_role
from app.devices import DeviceCreate, DeviceUpdate


def test_sprint2_mutation_role_accepts_owner_and_admin(monkeypatch):
    for role in ("owner", "admin"):
        monkeypatch.setattr(
            "app.organisations.require_membership",
            lambda organisation_id, auth, role=role: {"id": organisation_id, "role": role},
        )
        context = require_mutation_role(
            "11111111-1111-1111-1111-111111111111",
            AuthContext(user_id="22222222-2222-2222-2222-222222222222"),
        )
        assert context["role"] == role


def test_sprint2_mutation_role_rejects_operator(monkeypatch):
    monkeypatch.setattr(
        "app.organisations.require_membership",
        lambda organisation_id, auth: {"id": organisation_id, "role": "operator"},
    )
    with pytest.raises(HTTPException) as error:
        require_mutation_role(
            "11111111-1111-1111-1111-111111111111",
            AuthContext(user_id="22222222-2222-2222-2222-222222222222"),
        )
    assert error.value.status_code == 403
    assert error.value.detail == "Organisation admin role required"


def test_sprint2_device_requires_name_and_type():
    with pytest.raises(ValueError):
        DeviceCreate(name="", asset_type="Server")
    with pytest.raises(ValueError):
        DeviceCreate(name="Synthetic server", asset_type="")


def test_sprint2_device_rejects_invalid_ip():
    with pytest.raises(ValueError):
        DeviceCreate(name="Synthetic server", asset_type="Server", ip_address="not-an-ip")


def test_sprint2_device_update_accepts_partial_payload():
    payload = DeviceUpdate(location="Server room")
    assert payload.location == "Server room"
    assert payload.name is None


def test_sprint2_device_update_rejects_blank_required_fields():
    with pytest.raises(ValueError):
        DeviceUpdate(name=" ")
    with pytest.raises(ValueError):
        DeviceUpdate(asset_type=" ")
