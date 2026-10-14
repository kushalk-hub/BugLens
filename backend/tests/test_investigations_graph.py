"""Graph-path wiring: code locations persist and surface in the report."""


def test_report_contains_blueprints_location(monkeypatch):
    monkeypatch.setenv("SAMPLE_REPO_PATH", "sample_repo/src/tinyroute")
    from fastapi.testclient import TestClient

    from backend.app.main import app
    from shared.api_contracts.models import ReportResponse

    with TestClient(app) as client:
        created = client.post(
            "/api/v1/investigations",
            json={
                "title": "Child blueprint does not inherit parent prefix",
                "description": (
                    "register_blueprint loses /shop prefix, /items instead of /shop/items"
                ),
            },
        )
        assert created.status_code == 201
        report_response = client.get(f"/api/v1/investigations/{created.json()['id']}/report")
    assert report_response.status_code == 200
    report = ReportResponse.model_validate(report_response.json())
    assert any(c.file_path.endswith("blueprints.py") for c in report.code_locations)
