# Tiny Ledger — Architecture & Design Decisions

A take-home double-entry ledger API. This document explains the structure, the
reasoning behind each significant decision, and where the known gaps are.

---

## Table of Contents

1. [What it does](#1-what-it-does)
2. [How to run it](#2-how-to-run-it)
3. [API reference](#3-api-reference)
4. [Architecture overview](#4-architecture-overview)
5. [Layer-by-layer walkthrough](#5-layer-by-layer-walkthrough)
6. [Double-entry bookkeeping model](#6-double-entry-bookkeeping-model)
7. [Atomicity](#7-atomicity)
8. [Idempotency keys](#8-idempotency-keys)
9. [API design decisions](#9-api-design-decisions)
10. [Testing strategy](#10-testing-strategy)
11. [What I would do differently at production scale](#11-what-i-would-do-differently-at-production-scale)

---

## 1. What it does

A minimal HTTP ledger API that supports:

- Creating accounts
- Depositing and withdrawing money (with overdraft protection)
- Querying balance and paginated transaction history
- Safe retries via client-supplied idempotency keys

Every financial operation is stored as a **double-entry transaction** — two balanced
journal entries that always sum to zero. The balance of any account is derived by
replaying those entries, which means the ledger is self-auditing by construction.

---

## 2. How to run it

### Prerequisites

| Tool | Minimum version |
|------|----------------|
| Python | 3.12 |
| Node.js | 18 (only needed for local frontend dev) |
| Docker | any recent version (only needed for Docker path) |

---

### Option A — Docker (simplest, no local tooling required)

Builds the React frontend and Django API into a single image.

```bash
docker build -t tiny-ledger .
docker run -p 8000:8000 tiny-ledger
```

Open `http://localhost:8000` — the UI and API are both served from the same port.

> **Note:** The database lives inside the container and is reset on each `docker run`.
> To persist data across runs, mount a volume:
> ```bash
> docker run -p 8000:8000 -v $(pwd)/db.sqlite3:/app/db.sqlite3 tiny-ledger
> ```

---

### Option B — Local (API + frontend dev server)

**Step 1 — Python environment:**
```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

**Step 2 — Migrate and start the API:**
```bash
python manage.py migrate && python manage.py runserver
# API available at http://localhost:8000
# Swagger UI at http://localhost:8000/api/v1/schema/swagger-ui
```

**Step 4 (optional) — Start the frontend dev server in a second terminal:**
```bash
cd frontend
npm install
npm run dev
# UI available at http://localhost:5173
```

**Run tests** (venv must be active):
```bash
pytest   # 94 passed
```

**Postman collection** — import `postman/tiny-ledger.postman_collection.json` for a
ready-to-run set of requests covering all endpoints (create account, deposit,
withdrawal, balance, transaction history, idempotency replay and conflict).

---

## 3. API reference

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/v1/accounts` | Create account |
| `GET` | `/api/v1/accounts` | List accounts (cursor-paginated) |
| `GET` | `/api/v1/accounts/{id}` | Get account + current balance |
| `GET` | `/api/v1/accounts/{id}/balance` | Get balance |
| `POST` | `/api/v1/accounts/{id}/deposits` | Deposit |
| `POST` | `/api/v1/accounts/{id}/withdrawals` | Withdraw |
| `GET` | `/api/v1/accounts/{id}/transactions` | Transaction history (cursor-paginated) |
| `GET` | `/api/v1/schema` | OpenAPI schema (YAML) |
| `GET` | `/api/v1/schema/swagger-ui` | Swagger UI |

Mutation endpoints (`POST /deposits`, `POST /withdrawals`) require an
`Idempotency-Key: <string>` header (1–255 characters).

---

## 4. Architecture overview

The project follows a strict three-layer architecture where each layer has a single
dependency direction: API → Domain ← Infrastructure.

```
┌─────────────────────────────────────────────────┐
│  API layer  (ledger/api/)                        │
│  DRF views · serializers · pagination · errors  │
└────────────────────┬────────────────────────────┘
                     │ calls services, raises errors
┌────────────────────▼────────────────────────────┐
│  Domain layer  (ledger/domain/)                  │
│  Entities · Services · Repository Protocols      │
│  Pure Python — zero framework imports            │
└────────────────────┬────────────────────────────┘
                     │ Protocol implementations
┌────────────────────▼────────────────────────────┐
│  Infrastructure layer  (ledger/infrastructure/)  │
│  Django ORM models · Migrations · Repositories  │
└─────────────────────────────────────────────────┘
```

**The domain layer imports nothing from Django.** This is deliberate. Domain logic
(balance calculation, overdraft check, transaction construction) is testable with
plain `pytest` and in-memory fakes — no database, no HTTP, no test fixtures.

The infrastructure layer implements the repository Protocols defined in the domain,
translating between ORM rows and domain dataclasses. The API layer calls domain
services and handles HTTP concerns (serialization, error mapping, pagination).

---

## 5. Layer-by-layer walkthrough

### Domain layer (`ledger/domain/`)

**Entities** (`entities.py`) — frozen dataclasses with slots:
- `Account` — id (UUIDv7), name, created_at
- `Transaction` — id, description, created_at, entries tuple
- `Entry` — id, transaction_id, account_id, side (DEBIT/CREDIT), amount
- `Transaction.assert_balanced()` enforces the double-entry invariant at construction time

**Services** (`services.py`) — the only place that constructs transactions:
- `post_deposit` — debits user account, credits External
- `post_withdrawal` — checks balance, credits user account, debits External
- `compute_balance` — delegates to repository SUM aggregation
- `list_transactions` — delegates to repository with cursor support

**Repository Protocols** (`repositories.py`) — Python `Protocol` (structural typing):
```python
class AccountRepository(Protocol):
    def get(self, account_id: UUID) -> Account | None: ...
    def save(self, account: Account) -> None: ...
    def list_excluding(self, exclude_ids: set[UUID], *, limit: int, before_id: UUID | None) -> list[Account]: ...
```
The domain never imports the Django implementation. Unit tests pass in-memory fakes
that satisfy the same Protocol. No mocking framework needed.

**Error hierarchy** (`errors.py`) — every domain error carries a stable `code`
string and an `http_status`. The API exception handler translates them to RFC 7807
responses. HTTP knowledge never leaks into the domain.

```
DomainError
├── InvalidAmountError       400
├── InvalidNameError         400
├── InvalidCursorError       400
├── InvalidLimitError        400
├── AccountNotFoundError     404
├── InsufficientFundsError   409  ← conflict with balance state, not a bad request
├── IdempotencyConflictError 409  ← conflict with stored idempotency record
├── MissingIdempotencyKeyError   400
├── InvalidIdempotencyKeyError   400
└── *ImmutableError (×4)     500  ← internal invariant violations, client can't trigger
```

---

### Infrastructure layer (`ledger/infrastructure/`)

**ORM models** (`models.py`):
- `_ImmutableModel` base — overrides `save()` to reject updates after initial INSERT.
  Accounts and transactions are append-only; the ORM enforces this loudly rather than
  relying on "there's no update path in the API."
- `AccountModel`, `TransactionModel`, `EntryModel` — mirror domain entities
- `IdempotencyRecord` — write-once store, also inherits `_ImmutableModel`

**Migrations**:
- `0001_initial` — creates all tables
- `0002_seed_external` — data migration that inserts the External system account
  (the counterparty for all deposits/withdrawals) with a fixed sentinel UUID
- `0003_idempotency_record` — adds the idempotency table

**Repositories** (`repositories.py`):
- `DjangoTransactionRepository.balance_for_account()` — single `SUM(CASE WHEN side='DEBIT' ...)`
  aggregation rather than loading all entries into Python
- `DjangoTransactionRepository.save()` — `bulk_create` for entries to avoid N round-trips

---

### API layer (`ledger/api/`)

**Views** (`views.py`) — thin; all business logic lives in services:
- `_resolve_or_404` — treats the External sentinel account as non-existent from
  the client's perspective (users should never know it exists)
- `_MovementBaseView` — shared base for deposit/withdrawal with idempotency
  and atomic write in one place
- `_tx_to_response_dict(tx, account_id)` — derives user-facing `type` ("deposit" /
  "withdrawal") from which leg belongs to the requesting account; hides internal
  DEBIT/CREDIT accounting from the API consumer

**Serializers** (`serializers.py`) — deliberately thin:
- `UserTransactionSerializer` — exposes `{id, type, amount, description, created_at}`.
  No `entries` array, no internal account IDs, no DEBIT/CREDIT jargon.
- `_DecimalAsStringField` — always serializes Decimal as a string to preserve
  precision (no float conversion)

**Exception handler** (`exception_handler.py`) — RFC 7807 `application/problem+json`
for all errors. Clients get a consistent `{type, title, status, detail, code}` shape
regardless of which layer raised the error.

**Pagination** (`pagination.py`) — UUIDv7 cursor pagination:
- Cursor = base64(JSON `{id: <uuidv7>}`)
- Sort order is newest-first (`ORDER BY id DESC`); cursor means "give me items older
  than this one" — `WHERE id < cursor`
- Rejects v4/v1 UUIDs in cursors to prevent silent wrong-page bugs

---

## 6. Double-entry bookkeeping model

Every financial operation creates exactly one `Transaction` with exactly two `Entry`
rows. The entries must be balanced: one DEBIT and one CREDIT with equal amounts.

```
Deposit £100 into Alice's account:
  Transaction (id=TX1, description="Paycheck")
    Entry (account=Alice,    side=DEBIT,  amount=100.00)
    Entry (account=External, side=CREDIT, amount=100.00)

Withdrawal £30 from Alice's account:
  Transaction (id=TX2, description="ATM")
    Entry (account=External, side=DEBIT,  amount=30.00)
    Entry (account=Alice,    side=CREDIT, amount=30.00)

Alice's balance = SUM(DEBIT entries) - SUM(CREDIT entries)
               = 100.00 - 30.00 = 70.00 ✓
```

The **External account** is a sentinel (fixed UUID seeded by migration) that represents
the world outside the system. Every pound that enters the ledger comes from External;
every pound that leaves goes back to External. This preserves the global invariant that
the sum of all account balances across the entire ledger is always zero.

The External account is hidden from the API — `_resolve_or_404` returns 404 if a client
tries to use it directly, and it is excluded from the accounts list.

### Why not a simpler flat transfer table?

For this system every transaction is bilateral (exactly two parties). A flat
`transfer(debit_account, credit_account, amount)` table would be simpler and faster
to query. The transaction+entry model was chosen to demonstrate understanding of the
general-purpose double-entry pattern, which supports N-leg transactions (fee + principal
split, multi-currency conversion legs, tax withholding) that a real payment system needs.

---

## 7. Atomicity

Mutation endpoints wrap the service call and the idempotency record write in a single
`transaction.atomic()` block so both succeed or both roll back together. If the service
call raises (e.g. `InsufficientFundsError`), the transaction rolls back and no
idempotency record is stored — intentional, so retries re-execute rather than replaying
a cached failure.

---

## 8. Idempotency keys

Mutation endpoints (`POST /deposits`, `POST /withdrawals`) require an
`Idempotency-Key` header. This makes retries safe — a client that never received a
response can resend with the same key and get back the original response without a
second operation being executed.

### Protocol

1. Client generates a key (any opaque string, 1–255 chars) per intended operation
2. Server computes `SHA-256(account_id:amount)` as a conflict fingerprint
3. On first request: execute, store `(key, fingerprint, response_json, status_code)`
   inside the same `transaction.atomic()` as the service call — both commit or both
   roll back together
4. On replay (same key + same account + same amount): return stored response, skip execution
5. On conflict (same key + different account or amount): return 409 — this is a
   client programming error

### Key design decisions

**Why store inside the atomic block?** If the service call succeeds but the
idempotency record INSERT fails, the next retry would re-execute the operation.
Storing inside the same transaction guarantees atomicity.

**Why only store successful responses (201)?** A 409 Insufficient Funds response
means the account didn't have enough money. The client may fund the account and retry.
If we stored the failure, the retry would replay the 409 forever. Failed requests are
intentionally not stored so retries re-execute.

**Why SHA-256(account_id:amount) as the fingerprint?**  `description` is excluded
deliberately — it is advisory metadata that doesn't affect the ledger outcome.
The fingerprint detects the meaningful conflict: same key used against a different
account or a different amount.

**Replay returns 201, not 200.** The client's contract is: send a deposit request,
get 201 back. Whether the response came from execution or cache is an implementation
detail. Returning 200 on replay would force every client to handle two success codes.

---

## 9. API design decisions

### User-facing response shape

The API returns `{id, type, amount, description, created_at}` for transactions —
not the raw double-entry entries. Exposing DEBIT/CREDIT entries and the internal
External account UUID would leak accounting internals to clients that have no use
for them. `type` ("deposit" / "withdrawal") is derived from which leg of the
transaction belongs to the requesting account.

### HTTP status codes

| Situation | Status | Reasoning |
|---|---|---|
| Resource created | 201 | Standard |
| Bad field value (zero amount, blank name) | 400 | Request is always invalid |
| Missing/malformed header | 400 | Request is always invalid |
| Resource not found | 404 | Standard |
| Insufficient funds | **409** | Valid request, conflicts with current balance state |
| Idempotency key conflict | **409** | Valid request, conflicts with stored record |
| Internal invariant violated | 500 | Should never reach the client |

Insufficient funds is 409 (Conflict), not 422 (Unprocessable Entity). 422 means the
request body itself is invalid — but `{"amount": "100.00"}` is perfectly valid. It
fails because of server-side state (the current balance). That is the definition of
a conflict.

### RFC 7807 errors

All errors return `application/problem+json`:
```json
{
  "type": "https://tinyledger.example/errors/insufficient-funds",
  "title": "InsufficientFundsError",
  "status": 409,
  "detail": "Withdrawal of 100.00 exceeds available balance (70.00).",
  "instance": "/api/v1/accounts/abc/withdrawals",
  "code": "INSUFFICIENT_FUNDS"
}
```

The `code` field is a stable machine-readable string clients can switch on. The
`detail` is human-readable. Internal error messages never leak to the client.

### Cursor pagination

Sorted newest-first; cursor means "give me items older than this." This matches the
natural reading order for financial history (most recent first) and avoids the
instability of offset pagination (inserting a new transaction shifts all offsets).

UUIDv7 IDs are time-ordered, so the ID alone is a sufficient sort key — no secondary
`created_at` column needed in the cursor.

---

## 10. Testing strategy

**94 tests.** Two-tier structure:

### Unit tests (`ledger/tests/unit/`)

Pure Python, no database. The domain layer is tested by passing in-memory fakes that
satisfy the repository Protocols:

```python
def test_withdrawal_fails_when_balance_insufficient():
    accounts = InMemoryAccountRepository(...)
    transactions = InMemoryTransactionRepository(...)
    with pytest.raises(InsufficientFundsError):
        post_withdrawal(accounts=accounts, transactions=transactions, amount="200.00", ...)
```

Fast (milliseconds), no Django setup, catch logic errors without infrastructure noise.

### Integration tests (`ledger/tests/integration/`)

Full HTTP round-trips against a real (test) SQLite database. Every test is isolated —
`@pytest.mark.django_db` wraps each test in a transaction that is rolled back. Tests
use the DRF `APIClient` directly.

Coverage includes: account CRUD, deposit/withdrawal golden paths, error cases (zero
amount, unknown account, insufficient funds), idempotency replay + conflict, cursor
pagination round-trips, RFC 7807 error shape.

### What is not tested

- PostgreSQL-specific behaviour (IntegrityError on concurrent idempotency key inserts)
- Authentication (not implemented)

---

## 11. What I would do differently at production scale

### Storage

The current `SUM(entries)` balance query is O(N) — it gets slower as an account
accumulates history. A production system would maintain a running balance column
updated atomically in the same transaction as the entry INSERT, or use a checkpoint
pattern (store a periodic snapshot + sum only entries after it).

The transaction + entry table model is correct but over-engineered for a system where
every transaction is always bilateral. A flat `transfer(debit_account, credit_account,
amount)` table with two indexes would be simpler, faster, and support the same
balance/history queries in a single scan.

### Concurrency

Under concurrent mutations to the same account there is no row-level locking. On
PostgreSQL a production system would add `SELECT FOR UPDATE` inside the atomic block
to serialize balance reads and writes. The idempotency UNIQUE constraint provides a
safety net for duplicate key races: only one INSERT succeeds; the loser currently
propagates as a 500 and should be caught, re-fetched, and returned instead.

### Missing features

| Feature | Why it matters |
|---|---|
| Authentication + authorisation | Users should only see their own accounts |
| Currency field | `amount` is a bare Decimal — real money is `(amount, currency)` |
| Value date | Distinction between when a transaction was recorded vs when it takes effect |
| Transaction reversal | Append a reversing entry pair with a `reversal_of` FK |
| Idempotency TTL | Records stored indefinitely; a background job should expire after 24h |
| PostgreSQL + row locking | `SELECT FOR UPDATE` for balance serialisation, `SKIP LOCKED` for job queues, native `jsonb` |
| Structured logging + tracing | Every financial operation should be traceable |
| Rate limiting | Prevent accidental or malicious flooding |
| DB-level balance constraint | A trigger enforcing `SUM(debits) = SUM(credits)` per transaction catches bugs that bypass the application layer |
