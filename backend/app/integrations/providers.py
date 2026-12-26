from dataclasses import dataclass, field
from typing import Protocol

from app.utils.polyline import GeoPoint


@dataclass(frozen=True)
class ComputedRoute:
    distance_meters: int
    duration_seconds: int
    encoded_polyline: str
    data_source: str


@dataclass(frozen=True)
class PlaceSuggestionData:
    place_id: str
    main_text: str
    secondary_text: str | None
    description: str


@dataclass(frozen=True)
class PlaceLocationData:
    place_id: str
    name: str
    address: str | None
    latitude: float
    longitude: float
    data_source: str


@dataclass(frozen=True)
class RestaurantPlaceData:
    place_id: str
    name: str
    address: str | None
    latitude: float
    longitude: float
    rating: float | None = None
    review_count: int | None = None
    price_level: int | None = None
    cuisines: list[str] = field(default_factory=list)
    food_preference: str = "unknown"  # "vegetarian" | "non_vegetarian" | "unknown"
    phone_number: str | None = None
    opening_hours: list[str] | None = None
    photo_refs: list[str] = field(default_factory=list)
    google_maps_uri: str | None = None
    attribution: str | None = None
    data_source: str = "mock"


@dataclass(frozen=True)
class PhotoMediaData:
    content: bytes
    content_type: str


class RoutesProvider(Protocol):
    def compute_route(
        self,
        origin: GeoPoint,
        destination: GeoPoint,
        travel_mode: str = "DRIVE",
        intermediates: list[GeoPoint] | None = None,
    ) -> ComputedRoute: ...


class PlacesProvider(Protocol):
    def autocomplete(
        self,
        query: str,
        session_token: str | None = None,
    ) -> tuple[list[PlaceSuggestionData], str]: ...

    def get_location_details(
        self,
        place_id: str,
        session_token: str | None = None,
    ) -> PlaceLocationData: ...

    def search_restaurants_nearby(
        self,
        center: GeoPoint,
        radius_meters: float,
        max_results: int = 20,
    ) -> list[RestaurantPlaceData]: ...

    def get_restaurant_details(self, place_id: str) -> RestaurantPlaceData: ...

    def get_photo_media(self, photo_ref: str) -> PhotoMediaData: ...
