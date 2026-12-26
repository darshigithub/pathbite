from unittest.mock import patch


def test_health_check_connected(client):
    with patch("app.api.v1.health.check_database_connection", return_value=True):
        response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert body["maps_provider"] == "mock"


def test_health_check_degraded_when_db_unavailable(client):
    with patch("app.api.v1.health.check_database_connection", return_value=False):
        response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "degraded"
    assert body["database"] == "unavailable"


def test_root_health_endpoint(client):
    with patch("app.api.v1.health.check_database_connection", return_value=True):
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
