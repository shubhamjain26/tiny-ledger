"""Request and response serializers.

Validation is intentionally minimal — domain errors handle the meaningful
checks. Serializers translate primitives, enforce required fields, and shape
the response. Decimals are serialized as strings to preserve scale.
"""

from __future__ import annotations

from rest_framework import serializers

from ledger.domain.entities import NAME_MAX_LENGTH


class _DecimalAsStringField(serializers.DecimalField):
    """DecimalField that always serializes to a string and parses from string or
    decimal. We use this rather than DRF's default `coerce_to_string=True` to
    make the intent explicit and to centralize the policy.
    """

    def __init__(self, **kwargs):
        kwargs.setdefault("max_digits", 14)
        kwargs.setdefault("decimal_places", 2)
        kwargs.setdefault("coerce_to_string", True)
        super().__init__(**kwargs)


class CreateAccountSerializer(serializers.Serializer):
    # allow_blank=True so whitespace-only values reach Account.new(), which trims
    # and raises InvalidNameError (INVALID_NAME 400) via the exception handler.
    name = serializers.CharField(max_length=NAME_MAX_LENGTH, allow_blank=True)


class AccountSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    name = serializers.CharField(read_only=True)
    balance = _DecimalAsStringField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)


class MovementRequestSerializer(serializers.Serializer):
    amount = _DecimalAsStringField()
    description = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class UserTransactionSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    type = serializers.CharField(read_only=True)
    amount = _DecimalAsStringField(read_only=True)
    description = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)


class BalanceSerializer(serializers.Serializer):
    account_id = serializers.UUIDField(read_only=True)
    balance = _DecimalAsStringField(read_only=True)
    as_of = serializers.DateTimeField(read_only=True)
