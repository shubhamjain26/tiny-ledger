import uuid

import pytest


@pytest.fixture
def funded_account(api):
    aid = api.post("/api/v1/accounts", {"name": "Bob"}, format="json").json()["id"]
    api.post(
        f"/api/v1/accounts/{aid}/deposits",
        {"amount": "100.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    return aid


@pytest.mark.django_db
def test_withdrawal_succeeds_when_funded(api, funded_account):
    r = api.post(
        f"/api/v1/accounts/{funded_account}/withdrawals",
        {"amount": "30.00", "description": "ATM"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    assert r.status_code == 201
    body = r.json()
    assert body["type"] == "withdrawal"
    assert body["amount"] == "30.00"
    assert body["description"] == "ATM"


@pytest.mark.django_db
def test_withdrawal_exceeding_balance_returns_409(api, funded_account):
    r = api.post(
        f"/api/v1/accounts/{funded_account}/withdrawals",
        {"amount": "999.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    assert r.status_code == 409
    body = r.json()
    assert body["code"] == "INSUFFICIENT_FUNDS"


@pytest.mark.django_db
def test_withdrawal_at_balance_boundary_succeeds(api, funded_account):
    r = api.post(
        f"/api/v1/accounts/{funded_account}/withdrawals",
        {"amount": "100.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    assert r.status_code == 201
    balance = api.get(f"/api/v1/accounts/{funded_account}/balance").json()
    assert balance["balance"] == "0.00"
