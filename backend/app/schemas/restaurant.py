from typing import Literal

from pydantic import BaseModel, Field

FoodPreference = Literal["vegetarian", "non_vegetarian", "unknown"]
DetourStatus = Literal["available", "unavailable", "skipped"]
SortOption = Literal["rating", "detour_time", "detour_distance", "distance_to_route"]


class RestaurantSummary(BaseModel):
    place_id: str
    name: str
    address: str | None = None
    latitude: float
    longitude: float
    rating: float | None = None
    review_count: int | None = None
    price_level: int | None = None
    cuisines: list[str] = Field(default_factory=list)
    food_preference: FoodPreference = "unknown"
    distance_to_route_meters: int = Field(..., ge=0)
    detour_distance_meters: int | None = Field(default=None, ge=0)
    detour_duration_seconds: int | None = Field(default=None, ge=0)
    detour_status: DetourStatus = "skipped"
    photo_urls: list[str] = Field(default_factory=list)
    attribution: str | None = None


class RestaurantsAlongRouteResponse(BaseModel):
    route_id: str
    radius_km: float
    total: int
    page: int
    limit: int
    data_source: str
    restaurants: list[RestaurantSummary]


class RestaurantDetailsResponse(BaseModel):
    place_id: str
    name: str
    address: str | None = None
    latitude: float
    longitude: float
    rating: float | None = None
    review_count: int | None = None
    price_level: int | None = None
    cuisines: list[str] = Field(default_factory=list)
    food_preference: FoodPreference = "unknown"
    phone_number: str | None = None
    opening_hours: list[str] | None = None
    photo_urls: list[str] = Field(default_factory=list)
    google_maps_uri: str | None = None
    attribution: str | None = None
    data_source: str = "mock"
