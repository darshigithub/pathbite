from app.core.errors import AppError
from app.integrations.factory import get_routes_provider


def test_calculate_route_valid(client):
    payload = {
        "origin": {"latitude": 12.9716, "longitude": 77.5946},
        "destination": {"latitude": 12.2958, "longitude": 76.6394},
        "travel_mode": "DRIVE",
    }
    response = client.post("/api/v1/routes", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["route_id"]
    assert body["distance_meters"] > 100_000
    assert body["duration_seconds"] > 0
    assert len(body["encoded_polyline"]) > 10
    assert body["data_source"] == "mock"

    # Fetch stored route back
    fetch = client.get(f"/api/v1/routes/{body['route_id']}")
    assert fetch.status_code == 200
    assert fetch.json()["route_id"] == body["route_id"]


def test_calculate_route_invalid_coordinates(client):
    payload = {
        "origin": {"latitude": 99.0, "longitude": 77.5946},
        "destination": {"latitude": 12.2958, "longitude": 76.6394},
    }
    response = client.post("/api/v1/routes", json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_calculate_route_identical_locations_rejected(client):
    payload = {
        "origin": {"latitude": 12.9716, "longitude": 77.5946},
        "destination": {"latitude": 12.9716, "longitude": 77.5946},
    }
    response = client.post("/api/v1/routes", json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_get_route_not_found(client):
    response = client.get("/api/v1/routes/non-existent-id")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "ROUTE_NOT_FOUND"


def test_calculate_route_handles_provider_failure(client):
    class FailingRoutesProvider:
        def compute_route(self, origin, destination, travel_mode="DRIVE", intermediates=None):
            raise AppError(
                code="ROUTES_API_ERROR",
                message="External route service returned an error.",
                status_code=502,
            )

    client.app.dependency_overrides[get_routes_provider] = lambda: FailingRoutesProvider()
    try:
        response = client.post(
            "/api/v1/routes",
            json={
                "origin": {"latitude": 12.9716, "longitude": 77.5946},
                "destination": {"latitude": 12.2958, "longitude": 76.6394},
            },
        )
    finally:
        client.app.dependency_overrides.pop(get_routes_provider, None)

    assert response.status_code == 502
    assert response.json()["error"]["code"] == "ROUTES_API_ERROR"
