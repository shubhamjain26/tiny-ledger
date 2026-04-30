import base64
import json
import uuid

import pytest
import uuid_utils
from uuid import UUID

from ledger_fastapi.errors import InvalidCursorError, InvalidLimitError
from ledger_fastapi.pagination import decode_cursor, encode_cursor, parse_limit


def test_round_trip():
    uid = UUID(str(uuid_utils.uuid7()))
    assert decode_cursor(encode_cursor(uid)) == uid


def test_rejects_v4_uuid():
    bogus = base64.urlsafe_b64encode(
        json.dumps({"id": str(uuid.uuid4())}).encode()
    ).rstrip(b"=").decode()
    with pytest.raises(InvalidCursorError):
        decode_cursor(bogus)


def test_rejects_garbage_cursor():
    with pytest.raises(InvalidCursorError):
        decode_cursor("not-valid-base64!!!")


def test_parse_limit_default():
    assert parse_limit(None) == 50


def test_parse_limit_max():
    with pytest.raises(InvalidLimitError):
        parse_limit("201")


def test_parse_limit_zero():
    with pytest.raises(InvalidLimitError):
        parse_limit("0")
