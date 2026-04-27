from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from ledger.api import idempotency
from ledger.api.pagination import decode_cursor, encode_cursor, parse_limit
from ledger.api.serializers import (
    AccountSerializer,
    BalanceSerializer,
    CreateAccountSerializer,
    MovementRequestSerializer,
    UserTransactionSerializer,
)
from ledger.domain.entities import Account, Side
from ledger.domain.errors import AccountNotFoundError
from ledger.domain.services import compute_balance, list_transactions, post_deposit, post_withdrawal
from ledger.infrastructure.repositories import DjangoAccountRepository, DjangoTransactionRepository


def _external_id() -> uuid.UUID:
    return uuid.UUID(settings.EXTERNAL_ACCOUNT_ID)


def _resolve_or_404(repo: DjangoAccountRepository, account_id: uuid.UUID) -> Account:
    if account_id == _external_id():
        # Indistinguishable from "unknown" — clients should never know External exists.
        raise AccountNotFoundError(f"Account {account_id} not found.")
    account = repo.get(account_id)
    if account is None:
        raise AccountNotFoundError(f"Account {account_id} not found.")
    return account


def _account_response(account: Account, balance: Decimal) -> dict:
    return AccountSerializer({
        "id": account.id,
        "name": account.name,
        "balance": balance,
        "created_at": account.created_at,
    }).data


def _tx_to_response_dict(tx, account_id: uuid.UUID) -> dict:
    user_entry = next(e for e in tx.entries if e.account_id == account_id)
    return UserTransactionSerializer({
        "id": tx.id,
        "type": "deposit" if user_entry.side is Side.DEBIT else "withdrawal",
        "amount": user_entry.amount,
        "description": tx.description,
        "created_at": tx.created_at,
    }).data


class AccountListCreateView(APIView):
    def post(self, request):
        payload = CreateAccountSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        account = Account.new(name=payload.validated_data["name"])
        DjangoAccountRepository().save(account)
        return Response(
            _account_response(account, Decimal("0.00")),
            status=status.HTTP_201_CREATED,
        )

    def get(self, request):
        limit = parse_limit(request.query_params.get("limit"))
        cursor = request.query_params.get("cursor")
        before_id = decode_cursor(cursor) if cursor else None

        accounts_repo = DjangoAccountRepository()
        transactions_repo = DjangoTransactionRepository()
        accounts = accounts_repo.list_excluding(
            exclude_ids={_external_id()}, limit=limit, before_id=before_id
        )
        items = [_account_response(a, compute_balance(transactions_repo, a.id)) for a in accounts]
        next_cursor = encode_cursor(accounts[-1].id) if len(accounts) == limit else None
        return Response({"items": items, "next_cursor": next_cursor})


class AccountDetailView(APIView):
    def get(self, request, account_id: uuid.UUID):
        accounts_repo = DjangoAccountRepository()
        transactions_repo = DjangoTransactionRepository()
        account = _resolve_or_404(accounts_repo, account_id)
        balance = compute_balance(transactions_repo, account.id)
        return Response(_account_response(account, balance))


class _MovementBaseView(APIView):
    """Base for deposit/withdrawal views — shares the atomic boundary."""

    service = None  # set by subclass: post_deposit | post_withdrawal

    def post(self, request, account_id: uuid.UUID):
        # 1. Idempotency-Key is required on every mutation.
        key = idempotency.validate_key(request.headers.get("Idempotency-Key"))

        # 2. Parse and validate the request body.
        payload = MovementRequestSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        amount = payload.validated_data["amount"]
        description = payload.validated_data.get("description", "")

        # 3. Check for an existing idempotency record before doing any DB writes.
        request_hash = idempotency.build_request_hash(account_id, str(amount))
        cached = idempotency.lookup_record(key, request_hash)
        if cached is not None:
            # Intentional: replay returns the stored response without re-running
            # _resolve_or_404. The account was valid at the time of the original
            # request; accounts are immutable and never deleted, so it still is.
            return cached

        # 4. Pre-check account existence before the write.
        accounts_repo = DjangoAccountRepository()
        transactions_repo = DjangoTransactionRepository()
        _resolve_or_404(accounts_repo, account_id)

        # 5. Execute and store the idempotency record inside the same atomic block
        # so both succeed or both roll back together.
        with transaction.atomic():
            tx = self.service(
                accounts=accounts_repo,
                transactions=transactions_repo,
                external_id=_external_id(),
                account_id=account_id,
                amount=amount,
                description=description,
            )
            response_dict = _tx_to_response_dict(tx, account_id)
            # Only successful operations (status 201) are stored. A failed request
            # (e.g., InsufficientFundsError) raises before reaching here, so the
            # transaction rolls back and no record is created. A client retry will
            # re-execute rather than replay the stored failure — this is intentional.
            idempotency.save_record(key, request_hash, response_dict, 201)

        return Response(response_dict, status=status.HTTP_201_CREATED)


class DepositView(_MovementBaseView):
    service = staticmethod(post_deposit)


class WithdrawalView(_MovementBaseView):
    service = staticmethod(post_withdrawal)


class BalanceView(APIView):
    def get(self, request, account_id: uuid.UUID):
        accounts_repo = DjangoAccountRepository()
        transactions_repo = DjangoTransactionRepository()
        account = _resolve_or_404(accounts_repo, account_id)
        balance = compute_balance(transactions_repo, account.id)
        return Response(BalanceSerializer({
            "account_id": account.id,
            "balance": balance,
            "as_of": datetime.now(timezone.utc),
        }).data)


class TransactionListView(APIView):
    def get(self, request, account_id: uuid.UUID):
        limit = parse_limit(request.query_params.get("limit"))
        cursor_str = request.query_params.get("cursor")
        before_id = None
        if cursor_str:
            before_id = decode_cursor(cursor_str)

        accounts_repo = DjangoAccountRepository()
        transactions_repo = DjangoTransactionRepository()
        _resolve_or_404(accounts_repo, account_id)

        items = list_transactions(transactions_repo, account_id, limit=limit, before_id=before_id)
        serialized = [_tx_to_response_dict(tx, account_id) for tx in items]
        next_cursor = encode_cursor(items[-1].id) if len(items) == limit else None
        return Response({"items": serialized, "next_cursor": next_cursor})
