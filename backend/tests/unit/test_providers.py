from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.core.errors import AppError
from app.integrations.google_places import GooglePlacesProvider
from app.integrations.google_routes import GoogleRoutesProvider
from app.utils.polyline import GeoPoint


def test_google_routes_requires_api_key():
    with pytest.raises(AppError) as exc_info:
        GoogleRoutesProvider(api_key="")
    assert exc_info.value.code == "MAPS_CONFIG_ERROR"


def test_google_routes_success_parses_response():
    provider = GoogleRoutesProvider(api_key="test-key")
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "routes": [
            {
                "distanceMeters": 145000,
                "duration": "10800s",
                "polyline": {"encodedPolyline": "abc123"},
            }
        ]
    }

    with patch("app.integrations.google_routes.httpx.Client") as mock_client_cls:
        mock_client_cls.return_value.__enter__.return_value.post.return_value = mock_response
        result = provider.compute_route(
            origin=GeoPoint(12.9716, 77.5946),
            destination=GeoPoint(12.2958, 76.6394),
        )

    assert result.distance_meters == 145000
    assert result.duration_seconds == 10800
    assert result.encoded_polyline == "abc123"
    assert result.data_source == "google"


def test_google_routes_timeout_raises_app_error():
    provider = GoogleRoutesProvider(api_key="test-key")
    with patch("app.integrations.google_routes.httpx.Client") as mock_client_cls:
        mock_client_cls.return_value.__enter__.return_value.post.side_effect = httpx.TimeoutException("timeout")
        with pytest.raises(AppError) as exc_info:
            provider.compute_route(
                origin=GeoPoint(12.9716, 77.5946),
                destination=GeoPoint(12.2958, 76.6394),
            )
    assert exc_info.value.status_code == 504
    assert exc_info.value.code == "UPSTREAM_TIMEOUT"


def test_google_routes_upstream_error():
    provider = GoogleRoutesProvider(api_key="test-key")
    mock_response = MagicMock()
    mock_response.status_code = 500

    with patch("app.integrations.google_routes.httpx.Client") as mock_client_cls:
        mock_client_cls.return_value.__enter__.return_value.post.return_value = mock_response
        with pytest.raises(AppError) as exc_info:
            provider.compute_route(
                origin=GeoPoint(12.9716, 77.5946),
                destination=GeoPoint(12.2958, 76.6394),
            )
    assert exc_info.value.status_code == 502
    assert exc_info.value.code == "ROUTES_API_ERROR"


def test_google_places_autocomplete_and_dietary_mapping():
    provider = GooglePlacesProvider(api_key="test-key")
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "suggestions": [
            {
                "placePrediction": {
                    "placeId": "gp_1",
                    "text": {"text": "Bengaluru, Karnataka, India"},
                    "structuredFormat": {
                        "mainText": {"text": "Bengaluru"},
                        "secondaryText": {"text": "Karnataka, India"},
                    },
                }
            }
        ]
    }
    with patch("app.integrations.google_places.httpx.Client") as mock_client_cls:
        mock_client_cls.return_value.__enter__.return_value.post.return_value = mock_response
        suggestions, source = provider.autocomplete("Beng")

    assert source == "google"
    assert len(suggestions) == 1
    assert suggestions[0].place_id == "gp_1"
    assert suggestions[0].main_text == "Bengaluru"
