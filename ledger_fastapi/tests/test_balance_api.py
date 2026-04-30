import uuid


def test_balance_reflects_deposits_and_withdrawals(client):
    aid = client.post("/api/v1/accounts", json={"name": "Alice"}).json()["id"]
    client.post(f"/api/v1/accounts/{aid}/deposits", json={"amount": "100.00"},
                headers={"Idempotency-Key": str(uuid.uuid4())})
    client.post(f"/api/v1/accounts/{aid}/withdrawals", json={"amount": "40.50"},
                headers={"Idempotency-Key": str(uuid.uuid4())})
    r = client.get(f"/api/v1/accounts/{aid}/balance")
    assert r.status_code == 200
    body = r.json()
    assert body["account_id"] == aid
    assert body["balance"] == "59.50"
    assert "as_of" in body


def test_balance_of_unknown_account_returns_404(client):
    r = client.get("/api/v1/accounts/01900000-0000-7000-8000-000000000000/balance")
    assert r.status_code == 404
    assert r.json()["code"] == "ACCOUNT_NOT_FOUND"
