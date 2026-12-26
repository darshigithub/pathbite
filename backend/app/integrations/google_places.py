import httpx

from app.core.errors import AppError
from app.integrations.providers import (
    PhotoMediaData,
    PlaceLocationData,
    PlaceSuggestionData,
    RestaurantPlaceData,
)
from app.utils.polyline import GeoPoint

PLACES_BASE_URL = "https://places.googleapis.com/v1"

_PRICE_LEVEL_MAP = {
    "PRICE_LEVEL_FREE": 0,
    "PRICE_LEVEL_INEXPENSIVE": 1,
    "PRICE_LEVEL_MODERATE": 2,
    "PRICE_LEVEL_EXPENSIVE": 3,
    "PRICE_LEVEL_VERY_EXPENSIVE": 4,
}


def _map_food_preference(place: dict) -> str:
    veg = place.get("servesVegetarianFood")
    if veg is True:
        return "vegetarian"
    if veg is False:
        return "non_vegetarian"
    return "unknown"


def _map_place_to_restaurant(place: dict) -> RestaurantPlaceData:
    loc = place.get("location") or {}
    raw_types = place.get("types") or []
    cuisines = [t.replace("_", " ").title() for t in raw_types if t not in {"point_of_interest", "establishment"}]
    if place.get("primaryTypeDisplayName", {}).get("text"):
        primary = place["primaryTypeDisplayName"]["text"]
        if primary not in cuisines:
            cuisines.insert(0, primary)

    opening = place.get("regularOpeningHours") or {}
    opening_hours = opening.get("weekdayDescriptions")

    photos = place.get("photos") or []
    photo_refs = [p["name"] for p in photos if p.get("name")]

    attributions = place.get("attributions") or []
    attribution_text = ", ".join(
        a.get("provider", "") for a in attributions if a.get("provider")
    ) or "Google Maps"

    return RestaurantPlaceData(
        place_id=place.get("id", ""),
        name=(place.get("displayName") or {}).get("text", "Unknown Restaurant"),
        address=place.get("formattedAddress"),
        latitude=float(loc.get("latitude", 0.0)),
        longitude=float(loc.get("longitude", 0.0)),
        rating=float(place["rating"]) if place.get("rating") is not None else None,
        review_count=int(place["userRatingCount"]) if place.get("userRatingCount") is not None else None,
        price_level=_PRICE_LEVEL_MAP.get(place.get("priceLevel", "")),
        cuisines=cuisines[:5],
        food_preference=_map_food_preference(place),
        phone_number=place.get("internationalPhoneNumber") or place.get("nationalPhoneNumber"),
        opening_hours=opening_hours,
        photo_refs=photo_refs[:5],
        google_maps_uri=place.get("googleMapsUri"),
        attribution=attribution_text,
        data_source="google",
    )


class GooglePlacesProvider:
    """Google Places API (New) backend integration."""

    def __init__(self, api_key: str, timeout_seconds: float = 10.0) -> None:
        if not api_key:
            raise AppError(
                code="MAPS_CONFIG_ERROR",
                message="GOOGLE_MAPS_API_KEY is required when MAPS_PROVIDER=google.",
                status_code=500,
            )
        self._api_key = api_key
        self._timeout_seconds = timeout_seconds

    def _headers(self, field_mask: str | None = None) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self._api_key,
        }
        if field_mask:
            headers["X-Goog-FieldMask"] = field_mask
        return headers

    def autocomplete(
        self,
        query: str,
        session_token: str | None = None,
    ) -> tuple[list[PlaceSuggestionData], str]:
        payload: dict = {"input": query}
        if session_token:
            payload["sessionToken"] = session_token

        try:
            with httpx.Client(timeout=self._timeout_seconds) as client:
                response = client.post(
                    f"{PLACES_BASE_URL}/places:autocomplete",
                    json=payload,
                    headers=self._headers(),
                )
        except httpx.TimeoutException as exc:
            raise AppError(
                code="UPSTREAM_TIMEOUT",
                message="Location search timed out. Please try again.",
                status_code=504,
            ) from exc
        except httpx.HTTPError as exc:
            raise AppError(
                code="UPSTREAM_NETWORK_ERROR",
                message="Unable to reach location search service.",
                status_code=502,
            ) from exc

        if response.status_code >= 400:
            raise AppError(
                code="PLACES_API_ERROR",
                message="External location search service returned an error.",
                status_code=502,
                details={"upstream_status": response.status_code},
            )

        data = response.json()
        suggestions: list[PlaceSuggestionData] = []
        for item in data.get("suggestions") or []:
            pred = item.get("placePrediction") or {}
            place_id = pred.get("placeId")
            if not place_id:
                continue
            structured = pred.get("structuredFormat") or {}
            main_text = (structured.get("mainText") or {}).get("text") or (pred.get("text") or {}).get("text", "")
            secondary_text = (structured.get("secondaryText") or {}).get("text")
            description = (pred.get("text") or {}).get("text") or main_text
            suggestions.append(
                PlaceSuggestionData(
                    place_id=place_id,
                    main_text=main_text,
                    secondary_text=secondary_text,
                    description=description,
                )
            )
        return suggestions, "google"

    def get_location_details(
        self,
        place_id: str,
        session_token: str | None = None,
    ) -> PlaceLocationData:
        params = {"sessionToken": session_token} if session_token else None
        field_mask = "id,displayName,formattedAddress,location"
        try:
            with httpx.Client(timeout=self._timeout_seconds) as client:
                response = client.get(
                    f"{PLACES_BASE_URL}/places/{place_id}",
                    params=params,
                    headers=self._headers(field_mask=field_mask),
                )
        except httpx.TimeoutException as exc:
            raise AppError(
                code="UPSTREAM_TIMEOUT",
                message="Location lookup timed out. Please try again.",
                status_code=504,
            ) from exc
        except httpx.HTTPError as exc:
            raise AppError(
                code="UPSTREAM_NETWORK_ERROR",
                message="Unable to reach location lookup service.",
                status_code=502,
            ) from exc

        if response.status_code == 404:
            raise AppError(
                code="LOCATION_NOT_FOUND",
                message=f"Location '{place_id}' was not found.",
                status_code=404,
            )
        if response.status_code >= 400:
            raise AppError(
                code="PLACES_API_ERROR",
                message="External location lookup service returned an error.",
                status_code=502,
                details={"upstream_status": response.status_code},
            )

        data = response.json()
        loc = data.get("location") or {}
        if "latitude" not in loc or "longitude" not in loc:
            raise AppError(
                code="LOCATION_INCOMPLETE",
                message="Selected location did not include coordinates.",
                status_code=502,
            )
        return PlaceLocationData(
            place_id=data.get("id", place_id),
            name=(data.get("displayName") or {}).get("text", ""),
            address=data.get("formattedAddress"),
            latitude=float(loc["latitude"]),
            longitude=float(loc["longitude"]),
            data_source="google",
        )

    def search_restaurants_nearby(
        self,
        center: GeoPoint,
        radius_meters: float,
        max_results: int = 20,
    ) -> list[RestaurantPlaceData]:
        field_mask = (
            "places.id,places.displayName,places.formattedAddress,places.location,"
            "places.rating,places.userRatingCount,places.priceLevel,places.types,"
            "places.primaryTypeDisplayName,places.servesVegetarianFood,"
            "places.internationalPhoneNumber,places.regularOpeningHours,"
            "places.photos,places.googleMapsUri,places.attributions"
        )
        payload = {
            "includedTypes": ["restaurant"],
            "maxResultCount": min(max_results, 20),
            "locationRestriction": {
                "circle": {
                    "center": {
                        "latitude": center.latitude,
                        "longitude": center.longitude,
                    },
                    "radius": min(max(radius_meters, 100.0), 50000.0),
                }
            },
        }
        try:
            with httpx.Client(timeout=self._timeout_seconds) as client:
                response = client.post(
                    f"{PLACES_BASE_URL}/places:searchNearby",
                    json=payload,
                    headers=self._headers(field_mask=field_mask),
                )
        except httpx.TimeoutException as exc:
            raise AppError(
                code="UPSTREAM_TIMEOUT",
                message="Restaurant discovery timed out. Please try again.",
                status_code=504,
            ) from exc
        except httpx.HTTPError as exc:
            raise AppError(
                code="UPSTREAM_NETWORK_ERROR",
                message="Unable to reach restaurant discovery service.",
                status_code=502,
            ) from exc

        if response.status_code >= 400:
            raise AppError(
                code="PLACES_API_ERROR",
                message="External restaurant discovery service returned an error.",
                status_code=502,
                details={"upstream_status": response.status_code},
            )

        data = response.json()
        return [_map_place_to_restaurant(p) for p in (data.get("places") or []) if p.get("id")]

    def get_restaurant_details(self, place_id: str) -> RestaurantPlaceData:
        field_mask = (
            "id,displayName,formattedAddress,location,rating,userRatingCount,"
            "priceLevel,types,primaryTypeDisplayName,servesVegetarianFood,"
            "internationalPhoneNumber,nationalPhoneNumber,regularOpeningHours,"
            "photos,googleMapsUri,attributions"
        )
        try:
            with httpx.Client(timeout=self._timeout_seconds) as client:
                response = client.get(
                    f"{PLACES_BASE_URL}/places/{place_id}",
                    headers=self._headers(field_mask=field_mask),
                )
        except httpx.TimeoutException as exc:
            raise AppError(
                code="UPSTREAM_TIMEOUT",
                message="Restaurant details request timed out.",
                status_code=504,
            ) from exc
        except httpx.HTTPError as exc:
            raise AppError(
                code="UPSTREAM_NETWORK_ERROR",
                message="Unable to reach restaurant details service.",
                status_code=502,
            ) from exc

        if response.status_code == 404:
            raise AppError(
                code="RESTAURANT_NOT_FOUND",
                message=f"Restaurant '{place_id}' was not found.",
                status_code=404,
            )
        if response.status_code >= 400:
            raise AppError(
                code="PLACES_API_ERROR",
                message="External restaurant details service returned an error.",
                status_code=502,
                details={"upstream_status": response.status_code},
            )

        return _map_place_to_restaurant(response.json())

    def get_photo_media(self, photo_ref: str) -> PhotoMediaData:
        url = f"{PLACES_BASE_URL}/{photo_ref}/media"
        params = {"maxWidthPx": 800, "key": self._api_key}
        try:
            with httpx.Client(timeout=self._timeout_seconds, follow_redirects=True) as client:
                response = client.get(url, params=params)
        except httpx.HTTPError as exc:
            raise AppError(
                code="PHOTO_FETCH_ERROR",
                message="Unable to load restaurant photo.",
                status_code=502,
            ) from exc

        if response.status_code >= 400:
            raise AppError(
                code="PHOTO_NOT_FOUND",
                message="Restaurant photo is unavailable.",
                status_code=404,
            )
        content_type = response.headers.get("content-type", "image/jpeg")
        return PhotoMediaData(content=response.content, content_type=content_type)
