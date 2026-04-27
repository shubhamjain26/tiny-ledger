from rest_framework.test import APIRequestFactory

from ledger.api.exception_handler import problem_details_handler
from ledger.domain.errors import InsufficientFundsError


def test_problem_details_handler_translates_domain_error_to_rfc7807():
    factory = APIRequestFactory()
    drf_request = factory.get("/x")
    exc = InsufficientFundsError("Withdrawal of 100.00 exceeds available balance (50.00).")

    response = problem_details_handler(exc, {"request": drf_request})

    assert response is not None
    assert response.status_code == 409
    assert response["Content-Type"].startswith("application/problem+json")
    body = response.data
    assert body["status"] == 409
    assert body["code"] == "INSUFFICIENT_FUNDS"
    assert body["title"]  # non-empty
    assert "exceeds available" in body["detail"]


def test_problem_details_handler_falls_back_to_500_for_unknown_exception():
    factory = APIRequestFactory()
    drf_request = factory.get("/x")

    response = problem_details_handler(RuntimeError("boom"), {"request": drf_request})

    assert response.status_code == 500
    assert response["Content-Type"].startswith("application/problem+json")
    assert response.data["code"] == "INTERNAL_ERROR"
    # Internals must not leak.
    assert "boom" not in response.data["detail"]
