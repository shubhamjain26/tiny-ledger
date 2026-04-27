import uuid

import pytest


@pytest.mark.django_db
def test_balance_reflects_deposits_and_withdrawals(api):
    aid = api.post("/api/v1/accounts", {"name": "Alice"}, format="json").json()["id"]
    api.post(
        f"/api/v1/accounts/{aid}/deposits",
        {"amount": "100.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    api.post(
        f"/api/v1/accounts/{aid}/withdrawals",
        {"amount": "40.50"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    r = api.get(f"/api/v1/accounts/{aid}/balance")
    assert r.status_code == 200
    body = r.json()
    assert body["account_id"] == aid
    assert body["balance"] == "59.50"
    assert "as_of" in body
