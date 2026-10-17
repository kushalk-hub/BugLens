"""GET /api/v1/metrics: aggregated honest counts (hermetic via conftest override)."""


def test_metrics_counts_statuses_and_outcomes(client):
    client.post("/api/v1/investigations", json={"title": "A", "description": "a"})
    client.post("/api/v1/investigations", json={"title": "B", "description": "b"})

    response = client.get("/api/v1/metrics")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] >= 2
    assert sum(body["by_status"].values()) == body["total"]
    assert set(body["test_outcomes"]) <= {
        "PASSED", "FAILED", "INCONCLUSIVE", "NOT_RUN"
    }


def test_metrics_response_empty_database(client):
    response = client.get("/api/v1/metrics")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 0
    assert body["by_status"] == {}
    assert body["test_outcomes"] == {}
    assert body["avg_duration_ms"] is None
