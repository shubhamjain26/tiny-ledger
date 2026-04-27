"""Integration tests for the Idempotency-Key header on POST /deposits and POST /withdrawals."""

import uuid

import pytest


@pytest.fixture
def account_id(api):
    return api.post("/api/v1/accounts", {"name": "Alice"}, format="json").json()["id"]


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


# ── DB-layer helpers ──────────────────────────────────────────────────────────

@pytest.mark.django_db
def test_lookup_record_returns_none_for_unknown_key():
    from ledger.api.idempotency import lookup_record
    result = lookup_record("unknown-key", "deadbeef" * 8)
    assert result is None


@pytest.mark.django_db
def test_save_then_lookup_returns_stored_response():
    from ledger.api.idempotency import lookup_record, save_record
    request_hash = "a" * 64
    save_record("my-key", request_hash, {"id": "abc", "amount": "10.00"}, 201)
    response = lookup_record("my-key", request_hash)
    assert response is not None
    assert response.status_code == 201
    assert response.data["id"] == "abc"


@pytest.mark.django_db
def test_lookup_record_raises_conflict_on_different_hash():
    import pytest as _pytest
    from ledger.api.idempotency import lookup_record, save_record
    from ledger.domain.errors import IdempotencyConflictError
    save_record("conflict-key", "a" * 64, {"id": "abc"}, 201)
    with _pytest.raises(IdempotencyConflictError):
        lookup_record("conflict-key", "b" * 64)


@pytest.mark.django_db
def test_same_key_same_hash_replays_without_conflict():
    from ledger.api.idempotency import lookup_record, save_record
    request_hash = "c" * 64
    save_record("replay-key", request_hash, {"id": "xyz"}, 201)
    response = lookup_record("replay-key", request_hash)
    assert response is not None
    assert response.data["id"] == "xyz"


# ── Missing / invalid header ──────────────────────────────────────────────────

@pytest.mark.django_db
def test_missing_idempotency_key_returns_400(api, account_id):
    r = api.post(
        f"/api/v1/accounts/{account_id}/deposits",
        {"amount": "10.00"},
        format="json",
    )
    assert r.status_code == 400
    assert r.json()["code"] == "MISSING_IDEMPOTENCY_KEY"


@pytest.mark.django_db
def test_missing_idempotency_key_on_withdrawal_returns_400(api, funded_account):
    r = api.post(
        f"/api/v1/accounts/{funded_account}/withdrawals",
        {"amount": "10.00"},
        format="json",
    )
    assert r.status_code == 400
    assert r.json()["code"] == "MISSING_IDEMPOTENCY_KEY"


@pytest.mark.django_db
def test_idempotency_key_over_255_chars_returns_400(api, account_id):
    r = api.post(
        f"/api/v1/accounts/{account_id}/deposits",
        {"amount": "10.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY="k" * 256,
    )
    assert r.status_code == 400
    assert r.json()["code"] == "INVALID_IDEMPOTENCY_KEY"


@pytest.mark.django_db
def test_idempotency_key_empty_string_returns_400(api, account_id):
    r = api.post(
        f"/api/v1/accounts/{account_id}/deposits",
        {"amount": "10.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY="",
    )
    assert r.status_code == 400
    assert r.json()["code"] == "INVALID_IDEMPOTENCY_KEY"


@pytest.mark.django_db
def test_idempotency_key_at_255_chars_is_accepted(api, account_id):
    r = api.post(
        f"/api/v1/accounts/{account_id}/deposits",
        {"amount": "10.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY="k" * 255,
    )
    assert r.status_code == 201


# ── Replay (same key, same payload) ──────────────────────────────────────────

@pytest.mark.django_db
def test_replay_returns_identical_response(api, account_id):
    key = str(uuid.uuid4())
    r1 = api.post(
        f"/api/v1/accounts/{account_id}/deposits",
        {"amount": "25.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=key,
    )
    r2 = api.post(
        f"/api/v1/accounts/{account_id}/deposits",
        {"amount": "25.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=key,
    )
    assert r1.status_code == r2.status_code == 201
    assert r1.json()["id"] == r2.json()["id"]


@pytest.mark.django_db
def test_replay_does_not_double_charge(api, account_id):
    key = str(uuid.uuid4())
    api.post(
        f"/api/v1/accounts/{account_id}/deposits",
        {"amount": "50.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=key,
    )
    api.post(
        f"/api/v1/accounts/{account_id}/deposits",
        {"amount": "50.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=key,
    )
    balance = api.get(f"/api/v1/accounts/{account_id}/balance").json()["balance"]
    assert balance == "50.00", f"expected 50.00 but got {balance} — replay created a second deposit"


@pytest.mark.django_db
def test_withdrawal_replay_returns_identical_response(api, funded_account):
    key = str(uuid.uuid4())
    r1 = api.post(
        f"/api/v1/accounts/{funded_account}/withdrawals",
        {"amount": "20.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=key,
    )
    r2 = api.post(
        f"/api/v1/accounts/{funded_account}/withdrawals",
        {"amount": "20.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=key,
    )
    assert r1.status_code == r2.status_code == 201
    assert r1.json()["id"] == r2.json()["id"]
    balance = api.get(f"/api/v1/accounts/{funded_account}/balance").json()["balance"]
    assert balance == "80.00"


# ── Conflict (same key, different payload) ────────────────────────────────────

@pytest.mark.django_db
def test_conflict_on_different_amount_returns_409(api, account_id):
    key = str(uuid.uuid4())
    api.post(
        f"/api/v1/accounts/{account_id}/deposits",
        {"amount": "50.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=key,
    )
    r2 = api.post(
        f"/api/v1/accounts/{account_id}/deposits",
        {"amount": "99.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=key,
    )
    assert r2.status_code == 409
    assert r2.json()["code"] == "IDEMPOTENCY_CONFLICT"


@pytest.mark.django_db
def test_conflict_on_different_account_returns_409(api):
    key = str(uuid.uuid4())
    aid1 = api.post("/api/v1/accounts", {"name": "Alice"}, format="json").json()["id"]
    aid2 = api.post("/api/v1/accounts", {"name": "Bob"}, format="json").json()["id"]
    api.post(
        f"/api/v1/accounts/{aid1}/deposits",
        {"amount": "10.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=key,
    )
    r2 = api.post(
        f"/api/v1/accounts/{aid2}/deposits",
        {"amount": "10.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=key,
    )
    assert r2.status_code == 409
    assert r2.json()["code"] == "IDEMPOTENCY_CONFLICT"


# ── Different keys → independent operations ───────────────────────────────────

@pytest.mark.django_db
def test_different_keys_create_separate_transactions(api, account_id):
    r1 = api.post(
        f"/api/v1/accounts/{account_id}/deposits",
        {"amount": "10.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    r2 = api.post(
        f"/api/v1/accounts/{account_id}/deposits",
        {"amount": "10.00"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()),
    )
    assert r1.status_code == r2.status_code == 201
    assert r1.json()["id"] != r2.json()["id"]
    balance = api.get(f"/api/v1/accounts/{account_id}/balance").json()["balance"]
    assert balance == "20.00"
