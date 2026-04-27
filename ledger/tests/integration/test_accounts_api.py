import pytest


@pytest.mark.django_db
def test_create_account_returns_201_with_uuidv7_id(api):
    r = api.post("/api/v1/accounts", {"name": "Alice"}, format="json")
    assert r.status_code == 201
    body = r.json()
    assert body["name"] == "Alice"
    assert body["balance"] == "0.00"
    # UUIDv7 fingerprint: version nibble is 7
    assert body["id"][14] == "7"


@pytest.mark.django_db
def test_create_account_trims_name(api):
    r = api.post("/api/v1/accounts", {"name": "  Bob  "}, format="json")
    assert r.status_code == 201
    assert r.json()["name"] == "Bob"


@pytest.mark.django_db
def test_create_account_rejects_empty_name(api):
    r = api.post("/api/v1/accounts", {"name": "   "}, format="json")
    assert r.status_code == 400
    body = r.json()
    assert body["code"] == "INVALID_NAME"
    assert r["Content-Type"].startswith("application/problem+json")


@pytest.mark.django_db
def test_get_account_returns_balance(api):
    created = api.post("/api/v1/accounts", {"name": "Alice"}, format="json").json()
    r = api.get(f"/api/v1/accounts/{created['id']}")
    assert r.status_code == 200
    assert r.json()["balance"] == "0.00"


@pytest.mark.django_db
def test_get_unknown_account_returns_404_problem(api):
    r = api.get("/api/v1/accounts/01900000-0000-7000-8000-000000000000")
    assert r.status_code == 404
    body = r.json()
    assert body["code"] == "ACCOUNT_NOT_FOUND"


@pytest.mark.django_db
def test_get_external_account_returns_404_indistinguishable(api, external_id):
    # External must be unaddressable; status and code identical to unknown UUID.
    r = api.get(f"/api/v1/accounts/{external_id}")
    assert r.status_code == 404
    assert r.json()["code"] == "ACCOUNT_NOT_FOUND"


@pytest.mark.django_db
def test_list_accounts_excludes_external(api, external_id):
    api.post("/api/v1/accounts", {"name": "Alice"}, format="json")
    api.post("/api/v1/accounts", {"name": "Bob"}, format="json")
    r = api.get("/api/v1/accounts")
    assert r.status_code == 200
    body = r.json()
    ids = [item["id"] for item in body["items"]]
    assert str(external_id) not in ids
    assert len(body["items"]) == 2
    assert body["next_cursor"] is None
