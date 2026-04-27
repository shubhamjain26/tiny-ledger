from uuid import UUID

import pytest
import uuid_utils

from ledger.api.pagination import decode_cursor, encode_cursor
from ledger.domain.errors import InvalidCursorError


def _v7():
    return UUID(str(uuid_utils.uuid7()))


def _v4():
    import uuid
    return uuid.uuid4()


class TestCursorRoundTrip:
    def test_encode_then_decode_returns_same_id(self):
        original = _v7()
        decoded = decode_cursor(encode_cursor(original))
        assert decoded == original


class TestCursorValidation:
    def test_garbage_string_rejected(self):
        with pytest.raises(InvalidCursorError):
            decode_cursor("not-base64!!")

    def test_base64_with_non_json_payload_rejected(self):
        import base64
        bad = base64.urlsafe_b64encode(b"not-json").decode()
        with pytest.raises(InvalidCursorError):
            decode_cursor(bad)

    def test_v4_uuid_rejected(self):
        v4_cursor = encode_cursor(_v4())
        with pytest.raises(InvalidCursorError):
            decode_cursor(v4_cursor)

    def test_missing_id_field_rejected(self):
        import base64, json
        bad = base64.urlsafe_b64encode(json.dumps({"foo": "bar"}).encode()).decode()
        with pytest.raises(InvalidCursorError):
            decode_cursor(bad)
