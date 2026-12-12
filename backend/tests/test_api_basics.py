"""Error bodies, CORS and the API documentation."""

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_group_service
from app.main import app
from tests.conftest import make_user

ORIGIN = "http://localhost:5173"


def test_validation_error_lists_the_bad_fields(client: TestClient, admin_headers):
    response = client.post("/api/v1/subjects", json={"name": "Math"}, headers=admin_headers)

    assert response.status_code == 422
    assert response.json() == {
        "detail": "Validation failed",
        "errors": [{"field": "body.ects_credits", "message": "Field required"}],
    }


def test_validation_error_does_not_repeat_the_input(client: TestClient, admin_headers):
    response = client.post(
        "/api/v1/teachers", json={"password": "secret-123"}, headers=admin_headers
    )

    assert response.status_code == 422
    assert "secret-123" not in response.text


@pytest.mark.parametrize(
    "url",
    [
        "/api/v1/groups/99999999999",
        "/api/v1/schedule?group_id=99999999999",
        "/api/v1/groups?offset=99999999999999999999",
    ],
)
def test_huge_number_is_a_validation_error_not_a_crash(client: TestClient, admin_headers, url: str):
    response = client.get(url, headers=admin_headers)

    assert response.status_code == 422
    assert response.json()["detail"] == "A value is out of range or has invalid characters"


def test_unknown_url_has_a_detail_too(client: TestClient):
    response = client.get("/api/v1/nothing")

    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found"}


def test_unexpected_error_is_json_without_internals(db_session, client: TestClient):
    def broken_service():
        raise RuntimeError("secret internals")

    make_user(db_session, "user@example.edu")
    # raise_server_exceptions=False: see the response a real client would get.
    quiet = TestClient(app, raise_server_exceptions=False)
    token = quiet.post(
        "/api/v1/auth/login", data={"username": "user@example.edu", "password": "test-password"}
    ).json()["access_token"]
    app.dependency_overrides[get_group_service] = broken_service

    response = quiet.get("/api/v1/groups", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}


def preflight(client: TestClient, origin: str):
    return client.options(
        "/api/v1/groups",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Authorization",
        },
    )


def test_cors_allows_the_frontend(client: TestClient):
    response = preflight(client, ORIGIN)

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ORIGIN


def test_cors_rejects_other_origins(client: TestClient):
    response = preflight(client, "http://evil.example")

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_docs_describe_every_tag_and_our_422(client: TestClient):
    schema = client.get("/openapi.json").json()

    described = {tag["name"] for tag in schema["tags"]}
    operations = [op for path in schema["paths"].values() for op in path.values()]
    assert {tag for op in operations for tag in op["tags"]} == described
    for operation in operations:
        if "422" in operation["responses"]:
            ref = operation["responses"]["422"]["content"]["application/json"]["schema"]["$ref"]
            assert ref.endswith("/ValidationErrorResponse")
    assert "HTTPValidationError" not in schema["components"]["schemas"]
