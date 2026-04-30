from ledger_fastapi.constants import EXTERNAL_ACCOUNT_ID

EXTERNAL_ID = str(EXTERNAL_ACCOUNT_ID)


def test_create_account_returns_201_with_uuidv7_id(client):
    r = client.post("/api/v1/accounts", json={"name": "Alice"})
    assert r.status_code == 201
    body = r.json()
    assert body["name"] == "Alice"
    assert body["balance"] == "0.00"
    assert body["id"][14] == "7"


def test_create_account_trims_name(client):
    r = client.post("/api/v1/accounts", json={"name": "  Bob  "})
    assert r.status_code == 201
    assert r.json()["name"] == "Bob"


def test_create_account_rejects_empty_name(client):
    r = client.post("/api/v1/accounts", json={"name": "   "})
    assert r.status_code == 400
    body = r.json()
    assert body["code"] == "INVALID_NAME"
    assert r.headers["content-type"].startswith("application/problem+json")


def test_get_account_returns_balance(client):
    created = client.post("/api/v1/accounts", json={"name": "Alice"}).json()
    r = client.get(f"/api/v1/accounts/{created['id']}")
    assert r.status_code == 200
    assert r.json()["balance"] == "0.00"


def test_get_unknown_account_returns_404(client):
    r = client.get("/api/v1/accounts/01900000-0000-7000-8000-000000000000")
    assert r.status_code == 404
    assert r.json()["code"] == "ACCOUNT_NOT_FOUND"


def test_get_external_account_returns_404(client):
    r = client.get(f"/api/v1/accounts/{EXTERNAL_ID}")
    assert r.status_code == 404
    assert r.json()["code"] == "ACCOUNT_NOT_FOUND"


def test_list_accounts_exact_page_boundary_has_no_cursor(client):
    # 2 accounts, limit=2 — no more items, so next_cursor must be None
    client.post("/api/v1/accounts", json={"name": "Alice"})
    client.post("/api/v1/accounts", json={"name": "Bob"})
    r = client.get("/api/v1/accounts?limit=2")
    assert r.status_code == 200
    body = r.json()
    assert len(body["items"]) == 2
    assert body["next_cursor"] is None


def test_list_accounts_returns_total(client):
    client.post("/api/v1/accounts", json={"name": "Alice"})
    client.post("/api/v1/accounts", json={"name": "Bob"})
    r = client.get("/api/v1/accounts?limit=1")
    assert r.json()["total"] == 2


def test_create_account_missing_name_returns_422_problem_json(client):
    r = client.post("/api/v1/accounts", json={})
    assert r.status_code == 422
    body = r.json()
    assert body["code"] == "INVALID_REQUEST"
    assert r.headers["content-type"].startswith("application/problem+json")


def test_list_accounts_excludes_external(client):
    client.post("/api/v1/accounts", json={"name": "Alice"})
    client.post("/api/v1/accounts", json={"name": "Bob"})
    r = client.get("/api/v1/accounts")
    assert r.status_code == 200
    body = r.json()
    ids = [item["id"] for item in body["items"]]
    assert EXTERNAL_ID not in ids
    assert len(body["items"]) == 2
    assert body["next_cursor"] is None
