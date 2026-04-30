import uuid

import pytest


@pytest.fixture
def account_id(client):
    return client.post("/api/v1/accounts", json={"name": "Alice"}).json()["id"]


@pytest.fixture
def funded_account(client):
    aid = client.post("/api/v1/accounts", json={"name": "Bob"}).json()["id"]
    client.post(f"/api/v1/accounts/{aid}/deposits", json={"amount": "100.00"},
                headers={"Idempotency-Key": str(uuid.uuid4())})
    return aid


def test_missing_idempotency_key_returns_400(client, account_id):
    r = client.post(f"/api/v1/accounts/{account_id}/deposits", json={"amount": "10.00"})
    assert r.status_code == 400
    assert r.json()["code"] == "MISSING_IDEMPOTENCY_KEY"


def test_missing_key_on_withdrawal_returns_400(client, funded_account):
    r = client.post(f"/api/v1/accounts/{funded_account}/withdrawals", json={"amount": "10.00"})
    assert r.status_code == 400
    assert r.json()["code"] == "MISSING_IDEMPOTENCY_KEY"


def test_idempotency_key_over_255_chars_returns_400(client, account_id):
    r = client.post(f"/api/v1/accounts/{account_id}/deposits", json={"amount": "10.00"},
                    headers={"Idempotency-Key": "k" * 256})
    assert r.status_code == 400
    assert r.json()["code"] == "INVALID_IDEMPOTENCY_KEY"


def test_idempotency_key_255_chars_is_accepted(client, account_id):
    r = client.post(f"/api/v1/accounts/{account_id}/deposits", json={"amount": "10.00"},
                    headers={"Idempotency-Key": "k" * 255})
    assert r.status_code == 201


def test_replay_returns_identical_response(client, account_id):
    key = str(uuid.uuid4())
    r1 = client.post(f"/api/v1/accounts/{account_id}/deposits", json={"amount": "25.00"},
                     headers={"Idempotency-Key": key})
    r2 = client.post(f"/api/v1/accounts/{account_id}/deposits", json={"amount": "25.00"},
                     headers={"Idempotency-Key": key})
    assert r1.status_code == r2.status_code == 201
    assert r1.json()["id"] == r2.json()["id"]


def test_replay_does_not_double_charge(client, account_id):
    key = str(uuid.uuid4())
    for _ in range(2):
        client.post(f"/api/v1/accounts/{account_id}/deposits", json={"amount": "50.00"},
                    headers={"Idempotency-Key": key})
    balance = client.get(f"/api/v1/accounts/{account_id}/balance").json()["balance"]
    assert balance == "50.00"


def test_withdrawal_replay_returns_identical_response(client, funded_account):
    key = str(uuid.uuid4())
    r1 = client.post(f"/api/v1/accounts/{funded_account}/withdrawals", json={"amount": "20.00"},
                     headers={"Idempotency-Key": key})
    r2 = client.post(f"/api/v1/accounts/{funded_account}/withdrawals", json={"amount": "20.00"},
                     headers={"Idempotency-Key": key})
    assert r1.json()["id"] == r2.json()["id"]
    balance = client.get(f"/api/v1/accounts/{funded_account}/balance").json()["balance"]
    assert balance == "80.00"


def test_conflict_on_different_amount_returns_409(client, account_id):
    key = str(uuid.uuid4())
    client.post(f"/api/v1/accounts/{account_id}/deposits", json={"amount": "50.00"},
                headers={"Idempotency-Key": key})
    r2 = client.post(f"/api/v1/accounts/{account_id}/deposits", json={"amount": "99.00"},
                     headers={"Idempotency-Key": key})
    assert r2.status_code == 409
    assert r2.json()["code"] == "IDEMPOTENCY_CONFLICT"


def test_conflict_on_different_account_returns_409(client):
    key = str(uuid.uuid4())
    aid1 = client.post("/api/v1/accounts", json={"name": "Alice"}).json()["id"]
    aid2 = client.post("/api/v1/accounts", json={"name": "Bob"}).json()["id"]
    client.post(f"/api/v1/accounts/{aid1}/deposits", json={"amount": "10.00"},
                headers={"Idempotency-Key": key})
    r2 = client.post(f"/api/v1/accounts/{aid2}/deposits", json={"amount": "10.00"},
                     headers={"Idempotency-Key": key})
    assert r2.status_code == 409
    assert r2.json()["code"] == "IDEMPOTENCY_CONFLICT"


def test_different_keys_create_separate_transactions(client, account_id):
    r1 = client.post(f"/api/v1/accounts/{account_id}/deposits", json={"amount": "10.00"},
                     headers={"Idempotency-Key": str(uuid.uuid4())})
    r2 = client.post(f"/api/v1/accounts/{account_id}/deposits", json={"amount": "10.00"},
                     headers={"Idempotency-Key": str(uuid.uuid4())})
    assert r1.json()["id"] != r2.json()["id"]
    balance = client.get(f"/api/v1/accounts/{account_id}/balance").json()["balance"]
    assert balance == "20.00"
