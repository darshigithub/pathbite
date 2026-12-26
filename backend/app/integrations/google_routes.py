import re

import httpx

from app.core.errors import AppError
from app.integrations.providers import ComputedRoute
from app.utils.polyline import GeoPoint

ROUTES_API_URL = "https://routes.googleapis.com/directions/v2:computeRoutes"


def _parse_google_duration(duration_str: str | None) -> int:
    """Parse Google Routes API duration strings like '10800s' or '123.4s'."""
    if not duration_str:
        return 0
    match = re.match(r"^(\d+(?:\.\d+)?)s$", duration_str.strip())
    if not match:
        return 0
    return int(round(float(match.group(1))))


class GoogleRoutesProvider:
    """Google Routes API v2 backend integration."""

    def __init__(self, api_key: str, timeout_seconds: float = 10.0) -> None:
        if not api_key:
            raise AppError(
                code="MAPS_CONFIG_ERROR",
                message="GOOGLE_MAPS_API_KEY is required when MAPS_PROVIDER=google.",
                status_code=500,
            )
        self._api_key = api_key
        self._timeout_seconds = timeout_seconds

    def compute_route(
        self,
        origin: GeoPoint,
        destination: GeoPoint,
        travel_mode: str = "DRIVE",
        intermediates: list[GeoPoint] | None = None,
    ) -> ComputedRoute:
        payload: dict = {
            "origin": {
                "location": {
                    "latLng": {
                        "latitude": origin.latitude,
                        "longitude": origin.longitude,
                    }
                }
            },
            "destination": {
                "location": {
                    "latLng": {
                        "latitude": destination.latitude,
                        "longitude": destination.longitude,
                    }
                }
            },
            "travelMode": travel_mode,
            "routingPreference": "TRAFFIC_UNAWARE",
        }
        if intermediates:
            payload["intermediates"] = [
                {
                    "location": {
                        "latLng": {
                            "latitude": pt.latitude,
                            "longitude": pt.longitude,
                        }
                    }
                }
                for pt in intermediates
            ]

        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self._api_key,
            "X-Goog-FieldMask": "routes.distanceMeters,routes.duration,routes.polyline.encodedPolyline",
        }

        try:
            with httpx.Client(timeout=self._timeout_seconds) as client:
                response = client.post(ROUTES_API_URL, json=payload, headers=headers)
        except httpx.TimeoutException as exc:
            raise AppError(
                code="UPSTREAM_TIMEOUT",
                message="Route calculation timed out. Please try again.",
                status_code=504,
            ) from exc
        except httpx.HTTPError as exc:
            raise AppError(
                code="UPSTREAM_NETWORK_ERROR",
                message="Unable to reach route calculation service.",
                status_code=502,
            ) from exc

        if response.status_code >= 400:
            raise AppError(
                code="ROUTES_API_ERROR",
                message="External route service returned an error.",
                status_code=502,
                details={"upstream_status": response.status_code},
            )

        data = response.json()
        routes = data.get("routes") or []
        if not routes:
            raise AppError(
                code="ROUTE_NOT_FOUND",
                message="No route could be found between the selected locations.",
                status_code=404,
            )

        first = routes[0]
        encoded_polyline = (first.get("polyline") or {}).get("encodedPolyline") or ""
        if not encoded_polyline:
            raise AppError(
                code="ROUTE_INCOMPLETE",
                message="Route service did not return route geometry.",
                status_code=502,
            )

        return ComputedRoute(
            distance_meters=int(first.get("distanceMeters") or 0),
            duration_seconds=_parse_google_duration(first.get("duration")),
            encoded_polyline=encoded_polyline,
            data_source="google",
        )
