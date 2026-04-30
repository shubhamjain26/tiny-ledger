# Tiny Ledger — FastAPI

A double-entry ledger API built with FastAPI and an in-memory store. Supports account management, deposits, withdrawals, balance queries, and paginated transaction history.

---

## Table of Contents

1. [Overview](#1-overview)
2. [Assumptions](#2-assumptions)
3. [Architecture](#3-architecture)
4. [Design Decisions](#4-design-decisions)
5. [API Reference](#5-api-reference)
6. [Features](#6-features)
7. [Limitations](#7-limitations)
8. [Running Locally](#8-running-locally)
9. [Testing](#9-testing)

---

## 1. Overview

Tiny Ledger is a single-service HTTP API that models money movement using double-entry bookkeeping. Every deposit or withdrawal creates a balanced transaction with two journal entries — one DEBIT and one CREDIT — that always sum to zero. The account balance is derived by replaying those entries, making the ledger self-auditing by construction.

**Tech stack:** Python 3.13 · FastAPI · Pydantic v2 · uvicorn · pytest · uuid-utils

---

## 2. Assumptions

### Scope
- **Single-system ledger.** This models one ledger for one system — not a multi-tenant or multi-bank platform.
- **Deposits and withdrawals only.** The API supports money flowing in (deposit) and money flowing out (withdrawal). Peer-to-peer transfers between two user accounts are out of scope.
- **One counterparty: the External account.** Every deposit and withdrawal pairs the user's account against a single system-level "External" account, which represents the outside world (the bank, the payment network). This keeps the double-entry model closed and globally balanced without requiring a real banking integration.
- **No authentication.** Any caller can create accounts and post transactions. Auth is considered out of scope for this exercise.
- **No currency.** Amounts are bare decimals. A production system would treat money as `(amount, currency)`.

### Data model
- Every transaction has exactly two entries: one DEBIT and one CREDIT with equal amounts.
- The user-facing API returns `{ type, amount }` — the DEBIT/CREDIT internals and the External account are hidden from consumers.
- Amounts are represented as decimal strings (`"50.00"`) — never floats — to avoid precision loss.

---

## 3. Architecture

The codebase is a single `ledger_fastapi/` package with clear layer separation:

```
ledger_fastapi/
├── main.py          # FastAPI app, route handlers, exception handlers
├── services.py      # Domain logic: deposit, withdrawal, balance, history
├── store.py         # In-memory state: accounts, transactions, idempotency records
├── schemas.py       # Pydantic request/response models
├── money.py         # Amount parsing and validation
├── pagination.py    # UUIDv7 cursor encoding/decoding
├── idempotency.py   # Key validation, hash, lookup, save
├── errors.py        # Domain error hierarchy (code + http_status on every error)
└── constants.py     # NAME_MAX_LENGTH, EXTERNAL_ACCOUNT_ID — single source of truth
```

**Dependency direction:** `main.py` → `services.py` → `store.py`. Domain logic in `services.py` has no knowledge of HTTP. Route handlers in `main.py` are thin — they validate input, call services, and map results to responses.

### Double-entry model

```
Deposit £100 into Alice's account:
  Transaction
    Entry  account=Alice     side=DEBIT   amount=100.00
    Entry  account=External  side=CREDIT  amount=100.00

Withdrawal £30 from Alice:
  Transaction
    Entry  account=External  side=DEBIT   amount=30.00
    Entry  account=Alice     side=CREDIT  amount=30.00

Alice's balance = SUM(DEBIT entries) − SUM(CREDIT entries) = 100 − 30 = 70.00 ✓
```

The **External account** is a fixed-UUID sentinel seeded at startup. It is excluded from all list/detail endpoints — clients never see it.

---

## 4. Design Decisions

### Entries not exposed in the API
Transaction responses return `{ id, type, amount, description, created_at }`. The raw DEBIT/CREDIT entries are internal bookkeeping — the FE and API consumers have no use for them. `type` ("deposit" / "withdrawal") is derived at response time from which entry belongs to the requesting account.

### Amounts as strings
`balance` and `amount` are serialised as decimal strings (`"350.00"`). JavaScript `number` cannot represent all decimal values exactly. Clients should use a decimal library for arithmetic, not `parseFloat`.

### UUIDv7 for IDs
All IDs are UUIDv7 — time-ordered UUIDs. This means IDs double as a sort key for cursor pagination with no secondary timestamp column needed. The cursor validates that the UUID is v7, rejecting v4 cursors that would produce silent wrong-page results.

### Idempotency protocol
Mutation endpoints (`POST /deposits`, `POST /withdrawals`) require an `Idempotency-Key` header. The server stores a `SHA-256(account_id:amount)` fingerprint alongside the response. On replay (same key + same fingerprint): return the stored response, skip execution. On conflict (same key + different account or amount): return `409 IDEMPOTENCY_CONFLICT` — this is a client programming error. Failed operations (e.g. insufficient funds) are **not** stored, so retries re-execute.

### HTTP status codes

| Situation | Status | Reasoning |
|---|---|---|
| Resource created | `201` | Standard |
| Bad input (zero amount, blank name, missing field) | `400` / `422` | Request is inherently invalid |
| Resource not found | `404` | Standard |
| Insufficient funds | `409` | Valid request, conflicts with balance state |
| Idempotency key conflict | `409` | Valid request, conflicts with stored record |

Insufficient funds is `409 Conflict` — not `422`. The request body `{"amount": "999.00"}` is perfectly valid. It fails because of server-side state (the balance). That is a conflict, not a bad request.

### RFC 7807 error shape
All errors — domain errors and Pydantic validation errors — return `application/problem+json`:
```json
{
  "type": "https://tinyledger.example/errors/insufficient-funds",
  "title": "InsufficientFundsError",
  "status": 409,
  "detail": "Withdrawal of 100.00 exceeds balance (70.00).",
  "instance": "/api/v1/accounts/abc/withdrawals",
  "code": "INSUFFICIENT_FUNDS"
}
```
The `code` field is a stable machine-readable string. Clients switch on `code`, not `status`.

### Cursor pagination
Sorted newest-first. Cursor = `base64({"id": "<uuidv7>"})`. "Give me items older than this ID" maps to `WHERE id < cursor_id`. The `lim+1` trick detects whether a next page exists without a separate count query — if `lim+1` items are returned, a next cursor is set; otherwise `next_cursor` is `null`. A `total` count is also returned.

---

## 5. API Reference

Base URL: `http://localhost:8000/api/v1`

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/accounts` | Create account |
| `GET` | `/accounts` | List accounts (cursor-paginated, External excluded) |
| `GET` | `/accounts/{id}` | Get account + current balance |
| `GET` | `/accounts/{id}/balance` | Get balance |
| `POST` | `/accounts/{id}/deposits` | Deposit — requires `Idempotency-Key` header |
| `POST` | `/accounts/{id}/withdrawals` | Withdraw — requires `Idempotency-Key` header |
| `GET` | `/accounts/{id}/transactions` | Transaction history (cursor-paginated) |

**Interactive docs:** `http://localhost:8000/docs` (Swagger UI) · `http://localhost:8000/redoc`

**Pagination params:** `?limit=<1–200>` (default 50) · `?cursor=<next_cursor from previous response>`

---

## 6. Features

- Double-entry bookkeeping — every operation creates two balanced journal entries
- Overdraft protection — withdrawals rejected if amount exceeds current balance
- Idempotency — safe retries via client-supplied `Idempotency-Key` header
- UUIDv7 cursor pagination on accounts and transaction history
- RFC 7807 `application/problem+json` error responses — consistent shape across all error types including Pydantic validation errors
- Amounts as decimal strings — no float precision loss
- CORS enabled — browser-based frontends can connect directly
- Swagger UI and ReDoc served at `/docs` and `/redoc`

---

## 7. Limitations

- **In-memory only** — all data is lost on restart. No persistence layer.
- **No authentication** — any caller can access any account.
- **No transfers** — peer-to-peer movement between two user accounts is not supported.
- **No currency** — amounts are dimensionless decimals.
- **Single instance** — the in-memory store is not shareable across processes.
- **O(N) balance** — balance is computed by scanning all transactions; degrades with history size.

---

## 8. Running Locally

### Prerequisites

| Tool | Version |
|------|---------|
| Python | 3.12+ |
| Docker | any (optional) |
| Node.js | 18+ (optional, frontend only) |

### Option A — Direct (recommended)

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -e ".[dev]"

# 3. Start the API on port 8000
uvicorn ledger_fastapi.main:app --reload --port 8000
```

API is available at `http://localhost:8000`.
Interactive docs at `http://localhost:8000/docs`.

### Option B — Docker

```bash
docker build -t tiny-ledger .
docker run -p 8000:8000 tiny-ledger
```

### Option C — Frontend + API

Start the API first (Option A), then in a second terminal:

```bash
cd frontend
npm install
npm run dev
# UI at http://localhost:5173
```

### Postman Collection

Import `postman/tiny-ledger.postman_collection.json` into Postman for a ready-to-run collection covering all endpoints:

- Account create, list, detail, not-found
- Deposit — golden path, replay, missing key, zero amount, invalid field
- Withdrawal — golden path, insufficient funds, replay, idempotency conflict
- Balance
- Transaction history with pagination
- API docs (Swagger, ReDoc, OpenAPI JSON)

All assertions are included — run the collection with **Newman** for a full automated check:

```bash
npm install -g newman
newman run postman/tiny-ledger.postman_collection.json
```

---

## 9. Testing

**71 tests.** Run with:

```bash
pytest                        # all tests
pytest ledger_fastapi/ -v     # verbose
```

### Coverage

| Layer | What is tested |
|---|---|
| `money.py` | Valid amounts, zero, negative, float, excess precision, NaN |
| `pagination.py` | Cursor round-trip, v4 rejection, garbage input, limit bounds |
| `idempotency.py` | Key validation, hash determinism, replay, conflict |
| `store.py` | External account seeding, reset |
| `services.py` | Deposit/withdrawal entries, balance, overdraft |
| `schemas.py` | `NAME_MAX_LENGTH` wired from constants, Decimal serialised as string |
| API (via `TestClient`) | All endpoints — happy paths, error cases, pagination boundary, idempotency protocol |
