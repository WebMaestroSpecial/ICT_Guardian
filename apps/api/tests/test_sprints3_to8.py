import hashlib

import pytest

from app.agents import EnrolAgent, Telemetry, credential_hash
from app.alerts import AlertTransition
from app.monitoring import tcp_reachable
from app.tickets import TicketCreate, TicketCommentCreate, TicketUpdate


def test_sprint3_ticket_requires_title_category():
    with pytest.raises(ValueError):
        TicketCreate(title="", category="General")
    with pytest.raises(ValueError):
        TicketCreate(title="Printer issue", category="")


def test_sprint4_agent_enrolment_requires_device():
    with pytest.raises(ValueError):
        EnrolAgent(device_id="")


def test_sprint4_telemetry_rejects_percent_outside_bounds():
    with pytest.raises(ValueError):
        Telemetry(cpu_percent=101)
    with pytest.raises(ValueError):
        Telemetry(disk_percent=-1)


def test_sprint4_telemetry_rejects_oversized_payload():
    with pytest.raises(ValueError):
        Telemetry(metrics={"padding": "x" * 17000})


def test_sprint4_agent_credential_is_hashed():
    credential = "synthetic-agent-secret"
    assert credential_hash(credential) == hashlib.sha256(credential.encode("utf-8")).hexdigest()
    assert credential_hash(credential) != credential


def test_sprint5_alert_transition_accepts_note():
    transition = AlertTransition(note="Synthetic acknowledgement")
    assert transition.note == "Synthetic acknowledgement"


def test_sprint6_comment_requires_body():
    with pytest.raises(ValueError):
        TicketCommentCreate(body="")


def test_sprint6_ticket_update_accepts_status_and_assignment():
    payload = TicketUpdate(status="in_progress", assignee_id="11111111-1111-1111-1111-111111111111")
    assert payload.status == "in_progress"
    assert payload.assignee_id == "11111111-1111-1111-1111-111111111111"


def test_sprint4_tcp_address_rejects_public_scan_assumptions():
    reachable, latency, error = tcp_reachable("127.0.0.1", port=1, timeout=0.1)
    assert reachable is False
    assert latency is None
    assert error
