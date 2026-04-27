import uuid

import pytest


@pytest.fixture
def account_id(api):
    return api.post("/api/v1/accounts", {"name": "Alice"}, format="json").json()["id"]


@pytest.mark.django_db
def test_deposit_returns_balanced_transaction(api, account_id):
    r = api.post(
        f"/api/v1/accounts/{account_id}/deposits",
        {"amount": "50.00", "description": "Paycheck"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    assert r.status_code == 201
    body = r.json()
    assert body["type"] == "deposit"
    assert body["amount"] == "50.00"
    assert body["description"] == "Paycheck"
    assert "id" in body
    assert "created_at" in body


@pytest.mark.django_db
def test_deposit_rejects_zero_amount(api, account_id):
    r = api.post(
        f"/api/v1/accounts/{account_id}/deposits",
        {"amount": "0.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    assert r.status_code == 400
    assert r.json()["code"] == "INVALID_AMOUNT"


@pytest.mark.django_db
def test_deposit_to_unknown_account_returns_404(api):
    r = api.post(
        "/api/v1/accounts/01900000-0000-7000-8000-000000000000/deposits",
        {"amount": "1.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    assert r.status_code == 404
    assert r.json()["code"] == "ACCOUNT_NOT_FOUND"


@pytest.mark.django_db
def test_deposit_to_external_returns_404(api, external_id):
    r = api.post(
        f"/api/v1/accounts/{external_id}/deposits",
        {"amount": "1.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    assert r.status_code == 404
    assert r.json()["code"] == "ACCOUNT_NOT_FOUND"
