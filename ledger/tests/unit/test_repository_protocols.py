from ledger.domain.repositories import AccountRepository, TransactionRepository
from ledger.tests.unit.fakes import InMemoryAccountRepository, InMemoryTransactionRepository


def test_in_memory_account_repo_satisfies_protocol():
    # `isinstance` against a runtime_checkable Protocol is too lax (only checks
    # method existence, not signatures), but type-checking via static analysis
    # plus a structural smoke test is sufficient for this scope.
    repo: AccountRepository = InMemoryAccountRepository()
    assert hasattr(repo, "get")
    assert hasattr(repo, "save")
    assert hasattr(repo, "list_excluding")


def test_in_memory_transaction_repo_satisfies_protocol():
    repo: TransactionRepository = InMemoryTransactionRepository()
    assert hasattr(repo, "save")
    assert hasattr(repo, "entries_for_account")
    assert hasattr(repo, "transactions_for_account")
    assert hasattr(repo, "get")
