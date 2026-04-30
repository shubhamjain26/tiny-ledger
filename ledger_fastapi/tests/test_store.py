from uuid import UUID

from ledger_fastapi.constants import EXTERNAL_ACCOUNT_ID
from ledger_fastapi.store import Store


def test_store_seeds_external_on_init():
    s = Store()
    assert EXTERNAL_ACCOUNT_ID in s.accounts


def test_store_reset_clears_and_reseeds():
    extra_id = UUID("01900000-0000-7000-8000-000000000001")
    s = Store()
    s.accounts[extra_id] = object()
    s.reset()
    assert extra_id not in s.accounts
    assert EXTERNAL_ACCOUNT_ID in s.accounts
