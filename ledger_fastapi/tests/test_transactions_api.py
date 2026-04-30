import base64
import json
import uuid as _uuid

import pytest


@pytest.fixture
def account_with_history(client):
    aid = client.post("/api/v1/accounts", json={"name": "Alice"}).json()["id"]
    for amt in ["1.00", "2.00", "3.00", "4.00", "5.00"]:
        client.post(
            f"/api/v1/accounts/{aid}/deposits",
            json={"amount": amt, "description": amt},
            headers={"Idempotency-Key": str(_uuid.uuid4())},
        )
    return aid


def test_history_returns_total(client, account_with_history):
    r = client.get(f"/api/v1/accounts/{account_with_history}/transactions?limit=2")
    body = r.json()
    assert body["total"] == 5
    assert len(body["items"]) == 2


def test_history_returns_in_reverse_chronological_order(client, account_with_history):
    r = client.get(f"/api/v1/accounts/{account_with_history}/transactions")
    assert r.status_code == 200
    items = r.json()["items"]
    assert [t["description"] for t in items] == ["5.00", "4.00", "3.00", "2.00", "1.00"]


def test_history_pagination_round_trip(client, account_with_history):
    r1 = client.get(f"/api/v1/accounts/{account_with_history}/transactions?limit=2").json()
    assert [t["description"] for t in r1["items"]] == ["5.00", "4.00"]
    assert r1["next_cursor"] is not None
    r2 = client.get(
        f"/api/v1/accounts/{account_with_history}/transactions?limit=2&cursor={r1['next_cursor']}"
    ).json()
    assert [t["description"] for t in r2["items"]] == ["3.00", "2.00"]
    r3 = client.get(
        f"/api/v1/accounts/{account_with_history}/transactions?limit=2&cursor={r2['next_cursor']}"
    ).json()
    assert [t["description"] for t in r3["items"]] == ["1.00"]
    assert r3["next_cursor"] is None


def test_exact_page_boundary_has_no_cursor(client, account_with_history):
    # 5 transactions, limit=5 — no more items, so next_cursor must be None
    r = client.get(f"/api/v1/accounts/{account_with_history}/transactions?limit=5")
    assert r.status_code == 200
    body = r.json()
    assert len(body["items"]) == 5
    assert body["next_cursor"] is None


def test_invalid_limit_returns_400(client, account_with_history):
    r = client.get(f"/api/v1/accounts/{account_with_history}/transactions?limit=0")
    assert r.status_code == 400
    assert r.json()["code"] == "INVALID_LIMIT"


def test_invalid_cursor_returns_400(client, account_with_history):
    r = client.get(f"/api/v1/accounts/{account_with_history}/transactions?cursor=garbage")
    assert r.status_code == 400
    assert r.json()["code"] == "INVALID_CURSOR"


def test_v4_cursor_rejected(client, account_with_history):
    bogus = base64.urlsafe_b64encode(
        json.dumps({"id": str(_uuid.uuid4())}).encode()
    ).rstrip(b"=").decode()
    r = client.get(f"/api/v1/accounts/{account_with_history}/transactions?cursor={bogus}")
    assert r.status_code == 400
    assert r.json()["code"] == "INVALID_CURSOR"
