import uuid

import pytest


@pytest.fixture
def account_with_history(api):
    aid = api.post("/api/v1/accounts", {"name": "Alice"}, format="json").json()["id"]
    for amt in ["1.00", "2.00", "3.00", "4.00", "5.00"]:
        api.post(
            f"/api/v1/accounts/{aid}/deposits",
            {"amount": amt, "description": amt},
            format="json",
            HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
        )
    return aid


@pytest.mark.django_db
def test_history_returns_in_reverse_chronological_order(api, account_with_history):
    r = api.get(f"/api/v1/accounts/{account_with_history}/transactions")
    assert r.status_code == 200
    items = r.json()["items"]
    descriptions = [t["description"] for t in items]
    assert descriptions == ["5.00", "4.00", "3.00", "2.00", "1.00"]


@pytest.mark.django_db
def test_history_pagination_round_trip(api, account_with_history):
    r1 = api.get(f"/api/v1/accounts/{account_with_history}/transactions?limit=2").json()
    assert [t["description"] for t in r1["items"]] == ["5.00", "4.00"]
    assert r1["next_cursor"] is not None

    r2 = api.get(
        f"/api/v1/accounts/{account_with_history}/transactions?limit=2&cursor={r1['next_cursor']}"
    ).json()
    assert [t["description"] for t in r2["items"]] == ["3.00", "2.00"]

    r3 = api.get(
        f"/api/v1/accounts/{account_with_history}/transactions?limit=2&cursor={r2['next_cursor']}"
    ).json()
    assert [t["description"] for t in r3["items"]] == ["1.00"]
    assert r3["next_cursor"] is None


@pytest.mark.django_db
def test_invalid_limit_returns_400(api, account_with_history):
    r = api.get(f"/api/v1/accounts/{account_with_history}/transactions?limit=0")
    assert r.status_code == 400
    assert r.json()["code"] == "INVALID_LIMIT"


@pytest.mark.django_db
def test_invalid_cursor_returns_400(api, account_with_history):
    r = api.get(f"/api/v1/accounts/{account_with_history}/transactions?cursor=garbage")
    assert r.status_code == 400
    assert r.json()["code"] == "INVALID_CURSOR"


@pytest.mark.django_db
def test_v4_cursor_rejected(api, account_with_history):
    import base64, json, uuid
    bogus = base64.urlsafe_b64encode(json.dumps({"id": str(uuid.uuid4())}).encode()).rstrip(b"=").decode()
    r = api.get(f"/api/v1/accounts/{account_with_history}/transactions?cursor={bogus}")
    assert r.status_code == 400
    assert r.json()["code"] == "INVALID_CURSOR"
