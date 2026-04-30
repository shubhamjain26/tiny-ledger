import uuid

import pytest

from ledger_fastapi.constants import EXTERNAL_ACCOUNT_ID


@pytest.fixture
def funded_account(client):
    aid = client.post("/api/v1/accounts", json={"name": "Bob"}).json()["id"]
    client.post(
        f"/api/v1/accounts/{aid}/deposits",
        json={"amount": "100.00"},
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )
    return aid


def test_withdrawal_succeeds_with_entries(client, funded_account):
    r = client.post(
        f"/api/v1/accounts/{funded_account}/withdrawals",
        json={"amount": "30.00", "description": "ATM"},
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["description"] == "ATM"
    assert len(body["entries"]) == 2
    sides = {e["side"]: e for e in body["entries"]}
    assert sides["CREDIT"]["account_id"] == funded_account
    assert sides["CREDIT"]["amount"] == "30.00"
    assert sides["DEBIT"]["account_id"] == str(EXTERNAL_ACCOUNT_ID)


def test_withdrawal_exceeding_balance_returns_409(client, funded_account):
    r = client.post(
        f"/api/v1/accounts/{funded_account}/withdrawals",
        json={"amount": "999.00"},
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )
    assert r.status_code == 409
    assert r.json()["code"] == "INSUFFICIENT_FUNDS"


def test_withdrawal_at_balance_boundary_succeeds(client, funded_account):
    r = client.post(
        f"/api/v1/accounts/{funded_account}/withdrawals",
        json={"amount": "100.00"},
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )
    assert r.status_code == 201
    balance = client.get(f"/api/v1/accounts/{funded_account}/balance").json()
    assert balance["balance"] == "0.00"
