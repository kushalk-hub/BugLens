from datetime import UTC, datetime

from backend.app.auth.models import LEGACY_PROJECT_ID, ProjectRole
from backend.app.auth.security import hash_password
from backend.app.repositories.investigation_repository import InvestigationRecord


def _login(client, email="test-admin@example.com", password="test-password-long-enough"):
    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    return response


def test_protected_routes_require_a_session(auth_client):
    response = auth_client.get("/api/v1/projects")
    assert response.status_code == 401


def test_login_sets_http_only_session_and_csrf_cookie(auth_client):
    response = _login(auth_client)
    assert response.status_code == 200
    assert response.json()["user"]["email"] == "test-admin@example.com"
    cookie_headers = response.headers.get_list("set-cookie")
    session_cookie = next(value for value in cookie_headers if "buglens_session=" in value)
    csrf_cookie = next(value for value in cookie_headers if "buglens_session_csrf=" in value)
    assert "httponly" in session_cookie.lower()
    assert "httponly" not in csrf_cookie.lower()
    assert response.json()["csrf_token"]


def test_invalid_login_does_not_create_a_session(auth_client):
    response = _login(auth_client, password="incorrect-password")
    assert response.status_code == 401
    assert "buglens_session=" not in response.headers.get("set-cookie", "")


def test_cookie_authenticated_mutations_require_csrf(auth_client):
    assert _login(auth_client).status_code == 200
    response = auth_client.post("/api/v1/projects", json={"name": "New", "slug": "new"})
    assert response.status_code == 403


def test_authenticated_user_cannot_read_another_projects_investigation(
    auth_client, auth_repository, repository
):
    login = _login(auth_client)
    assert login.status_code == 200
    csrf = login.json()["csrf_token"]
    auth_client.headers.update({"X-CSRF-Token": csrf})

    project_response = auth_client.post(
        "/api/v1/projects", json={"name": "Second project", "slug": "second-project"}
    )
    assert project_response.status_code == 201
    second_project_id = project_response.json()["id"]

    other_user = auth_repository.create_user(
        "viewer@example.com", "Viewer", hash_password("viewer-password-long-enough")
    )
    auth_repository.add_member(second_project_id, other_user.id, ProjectRole.VIEWER)

    investigation_id = "11111111-1111-4111-8111-111111111111"
    now = datetime.now(UTC)
    repository.create(
        InvestigationRecord(
            id=investigation_id,
            status="COMPLETED",
            title="Private finding",
            description="belongs to legacy",
            source="MANUAL",
            created_at=now,
            updated_at=now,
            project_id=LEGACY_PROJECT_ID,
        )
    )

    auth_client.post(
        "/api/v1/auth/logout",
        headers={"X-CSRF-Token": csrf},
    )
    viewer_login = _login(
        auth_client, email="viewer@example.com", password="viewer-password-long-enough"
    )
    assert viewer_login.status_code == 200
    response = auth_client.get(f"/api/v1/investigations/{investigation_id}")
    assert response.status_code == 404


def test_logout_revokes_session(auth_client):
    login = _login(auth_client)
    csrf = login.json()["csrf_token"]
    logout = auth_client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf})
    assert logout.status_code == 204
    assert auth_client.get("/api/v1/auth/me").status_code == 401


def test_viewer_cannot_create_investigation_in_project(auth_client, auth_repository):
    owner_login = _login(auth_client)
    csrf = owner_login.json()["csrf_token"]
    auth_client.headers.update({"X-CSRF-Token": csrf})
    project_response = auth_client.post(
        "/api/v1/projects", json={"name": "Viewer project", "slug": "viewer-project"}
    )
    project_id = project_response.json()["id"]
    viewer = auth_repository.create_user(
        "create-viewer@example.com", "Create Viewer", hash_password("viewer-password-long-enough")
    )
    auth_repository.add_member(project_id, viewer.id, ProjectRole.VIEWER)
    auth_client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf})
    login = _login(
        auth_client, email="create-viewer@example.com", password="viewer-password-long-enough"
    )
    auth_client.headers.update({"X-CSRF-Token": login.json()["csrf_token"]})

    response = auth_client.post(
        "/api/v1/investigations",
        json={"title": "Forbidden", "description": "viewer attempt", "project_id": project_id},
    )
    assert response.status_code == 403
