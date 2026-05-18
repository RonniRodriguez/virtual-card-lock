from datetime import date
from decimal import Decimal

from fastapi.testclient import TestClient

from virtual_card_auto_lock.api import create_app
from virtual_card_auto_lock.stores.memory import InMemoryStore


def test_admin_ui_served():
    client = TestClient(create_app(store=InMemoryStore()))
    response = client.get("/admin/", follow_redirects=True)
    assert response.status_code == 200
    assert "Virtual Card Auto Lock" in response.text


def test_full_auto_lock_flow():
    client = TestClient(create_app(store=InMemoryStore()))

    program = client.post(
        "/programs",
        json={
            "program_name": "Demo Corp Cards",
            "lock_on_expiration": True,
            "lock_on_lost_or_stolen": True,
            "lock_on_overdraft": True,
            "overdraft_grace_amount": "0",
            "expiration_grace_days": 0,
        },
    ).json()
    program_id = program["program_id"]

    card = client.post(
        "/cards",
        json={
            "program_id": program_id,
            "holder_name": "Jordan Lee",
            "last_four": "1234",
            "expiration_date": "2026-06-30",
            "credit_limit": "5000",
            "available_balance": "100",
        },
    ).json()
    card_id = card["id"]
    assert card["status"] == "active"

    locked = client.post(f"/cards/{card_id}/report-lost", json={"stolen": False}).json()
    assert locked["status"] == "locked"
    assert locked["lock_reason"] == "reported_lost"

    events = client.get(f"/cards/{card_id}/lock-events").json()
    assert len(events) == 1
    assert events[0]["reason"] == "reported_lost"


def test_overdraft_locks_card():
    client = TestClient(create_app(store=InMemoryStore()))
    program_id = client.post("/programs", json={"program_name": "Ops"}).json()["program_id"]
    card_id = client.post(
        "/cards",
        json={
            "program_id": program_id,
            "holder_name": "Sam",
            "last_four": "9999",
            "expiration_date": "2027-01-01",
            "credit_limit": "200",
            "available_balance": "50",
        },
    ).json()["id"]

    locked = client.post(
        f"/cards/{card_id}/transactions",
        json={"amount": "100"},
    ).json()
    assert locked["status"] == "locked"
    assert locked["lock_reason"] == "overdraft"


def test_batch_expiration_job():
    client = TestClient(create_app(store=InMemoryStore()))
    program_id = client.post("/programs", json={"program_name": "Batch Test"}).json()[
        "program_id"
    ]
    client.post(
        "/cards",
        json={
            "program_id": program_id,
            "holder_name": "Expired Card",
            "last_four": "0001",
            "expiration_date": "2023-01-01",
            "credit_limit": "1000",
        },
    )

    result = client.post("/jobs/evaluate-policies", params={"as_of": "2025-01-01"}).json()
    assert result["locked_count"] == 1
    assert result["cards"][0]["reason"] == "expired"
