"""Graphify E2E: BL-001 localizes to file+function through HTTP + persisted report."""


def test_e2e_bl001_file_and_function(monkeypatch):
    monkeypatch.setenv("SAMPLE_REPO_PATH", "sample_repo/src/tinyroute")
    from fastapi.testclient import TestClient

    from backend.app.main import app
    from shared.api_contracts.models import ReportResponse

    with TestClient(app) as client:
        created = client.post(
            "/api/v1/investigations",
            json={
                "title": "Child blueprint does not inherit parent prefix",
                "description": "BL-001 register_blueprint /shop/items",
            },
        )
        assert created.status_code == 201
        rep = ReportResponse.model_validate(
            client.get(f"/api/v1/investigations/{created.json()['id']}/report").json()
        )
    top = rep.code_locations[0]
    assert top.file_path.endswith("blueprints.py") and top.symbol == "register_blueprint"
