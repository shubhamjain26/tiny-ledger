import uuid

import pytest

from ledger_fastapi.constants import EXTERNAL_ACCOUNT_ID


@pytest.fixture
def account_id(client):
    return client.post("/api/v1/accounts", json={"name": "Alice"}).json()["id"]


def test_deposit_returns_201_with_entries(client, account_id):
    r = client.post(
        f"/api/v1/accounts/{account_id}/deposits",
        json={"amount": "50.00", "description": "Paycheck"},
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["description"] == "Paycheck"
    assert "id" in body
    assert "created_at" in body
    assert "entries" in body
    assert len(body["entries"]) == 2
    sides = {e["side"]: e for e in body["entries"]}
    assert sides["DEBIT"]["account_id"] == account_id
    assert sides["DEBIT"]["amount"] == "50.00"
    assert sides["CREDIT"]["account_id"] == str(EXTERNAL_ACCOUNT_ID)


def test_deposit_rejects_zero_amount(client, account_id):
    r = client.post(
        f"/api/v1/accounts/{account_id}/deposits",
        json={"amount": "0.00"},
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )
    assert r.status_code == 400
    assert r.json()["code"] == "INVALID_AMOUNT"


def test_deposit_to_unknown_account_returns_404(client):
    r = client.post(
        "/api/v1/accounts/01900000-0000-7000-8000-000000000000/deposits",
        json={"amount": "1.00"},
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )
    assert r.status_code == 404
    assert r.json()["code"] == "ACCOUNT_NOT_FOUND"


def test_deposit_to_external_returns_404(client):
    r = client.post(
        f"/api/v1/accounts/{EXTERNAL_ACCOUNT_ID}/deposits",
        json={"amount": "1.00"},
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )
    assert r.status_code == 404
    assert r.json()["code"] == "ACCOUNT_NOT_FOUND"
