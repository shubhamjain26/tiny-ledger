import pytest


@pytest.mark.django_db
def test_unsupported_media_type_returns_415(api):
    r = api.post("/api/v1/accounts", data="name=Alice", content_type="text/plain")
    assert r.status_code == 415
    assert r.json()["code"] == "UNSUPPORTED_MEDIA_TYPE"


@pytest.mark.django_db
def test_malformed_json_returns_400(api):
    r = api.post("/api/v1/accounts", data="{not-json", content_type="application/json")
    assert r.status_code == 400
    assert r.json()["code"] == "INVALID_REQUEST_BODY"


@pytest.mark.django_db
def test_method_not_allowed_returns_405(api):
    aid = api.post("/api/v1/accounts", {"name": "Alice"}, format="json").json()["id"]
    r = api.delete(f"/api/v1/accounts/{aid}")
    assert r.status_code == 405
    assert r.json()["code"] == "METHOD_NOT_ALLOWED"


@pytest.mark.django_db
def test_problem_json_content_type_on_errors(api):
    r = api.get("/api/v1/accounts/01900000-0000-7000-8000-000000000000")
    assert r["Content-Type"].startswith("application/problem+json")
