from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.integrations.providers import PlacesProvider, RestaurantPlaceData
from app.models.restaurant_cache import RestaurantCache
from app.schemas.restaurant import RestaurantDetailsResponse
from app.services.route_service import StoredRoute
from app.utils.polyline import (
    GeoPoint,
    decode_polyline,
    min_distance_to_polyline_meters,
    sample_route_points,
)


@dataclass(frozen=True)
class DiscoveredRestaurant:
    place: RestaurantPlaceData
    distance_to_route_meters: int
    detour_distance_meters: int | None = None
    detour_duration_seconds: int | None = None
    detour_status: str = "skipped"


def build_photo_proxy_urls(photo_refs: list[str], api_v1_prefix: str = "/api/v1") -> list[str]:
    return [f"{api_v1_prefix}/restaurants/photos/{quote(ref, safe='')}" for ref in photo_refs]


class RestaurantService:
    def __init__(
        self,
        places_provider: PlacesProvider,
        db: Session | None = None,
        settings: Settings | None = None,
    ) -> None:
        self._places_provider = places_provider
        self._db = db
        self._settings = settings or get_settings()

    def discover_along_route(
        self,
        route: StoredRoute,
        radius_km: float | None = None,
        max_results: int | None = None,
    ) -> tuple[list[DiscoveredRestaurant], str]:
        effective_radius_km = (
            radius_km if radius_km is not None else self._settings.default_route_radius_km
        )
        effective_max = (
            max_results if max_results is not None else self._settings.max_restaurant_results
        )
        radius_meters = effective_radius_km * 1000.0

        polyline_points = decode_polyline(route.encoded_polyline)
        if not polyline_points:
            polyline_points = [route.origin, route.destination]

        # Sample overlapping circles across the entire route so mid-route restaurants are covered.
        spacing_meters = max(radius_meters * 1.5, 2000.0)
        sample_centers = sample_route_points(polyline_points, spacing_meters=spacing_meters)

        # Search radius for each circle slightly exceeds corridor width to avoid gaps between samples.
        search_circle_radius = min(max(radius_meters * 1.25, 1000.0), 50_000.0)

        deduped: dict[str, DiscoveredRestaurant] = {}
        data_source = route.data_source

        for center in sample_centers:
            found = self._places_provider.search_restaurants_nearby(
                center=center,
                radius_meters=search_circle_radius,
                max_results=20,
            )
            for place in found:
                if not place.place_id or place.place_id in deduped:
                    continue
                data_source = place.data_source
                dist_meters = min_distance_to_polyline_meters(
                    GeoPoint(place.latitude, place.longitude),
                    polyline_points,
                )
                # Strictly exclude restaurants outside the configured route corridor.
                if dist_meters <= radius_meters:
                    deduped[place.place_id] = DiscoveredRestaurant(
                        place=place,
                        distance_to_route_meters=int(round(dist_meters)),
                    )
                    self._upsert_cache(place)

        results = sorted(deduped.values(), key=lambda item: item.distance_to_route_meters)
        return results[:effective_max], data_source

    def get_details(self, place_id: str) -> RestaurantDetailsResponse:
        cached = self._get_valid_cache(place_id)
        if cached is not None:
            place = cached
        else:
            place = self._places_provider.get_restaurant_details(place_id)
            self._upsert_cache(place)

        return RestaurantDetailsResponse(
            place_id=place.place_id,
            name=place.name,
            address=place.address,
            latitude=place.latitude,
            longitude=place.longitude,
            rating=place.rating,
            review_count=place.review_count,
            price_level=place.price_level,
            cuisines=place.cuisines,
            food_preference=place.food_preference
            if place.food_preference in {"vegetarian", "non_vegetarian", "unknown"}
            else "unknown",
            phone_number=place.phone_number,
            opening_hours=place.opening_hours,
            photo_urls=build_photo_proxy_urls(place.photo_refs, self._settings.api_v1_prefix),
            google_maps_uri=place.google_maps_uri,
            attribution=place.attribution,
            data_source=place.data_source,
        )

    def _get_valid_cache(self, place_id: str) -> RestaurantPlaceData | None:
        if self._db is None:
            return None
        try:
            now = datetime.now(timezone.utc)
            stmt = select(RestaurantCache).where(
                RestaurantCache.google_place_id == place_id,
                RestaurantCache.expires_at > now,
            )
            row = self._db.execute(stmt).scalar_one_or_none()
            if row is None:
                return None
            return RestaurantPlaceData(
                place_id=row.google_place_id,
                name=row.name,
                address=row.address,
                latitude=row.latitude,
                longitude=row.longitude,
                rating=row.rating,
                review_count=row.review_count,
                price_level=row.price_level,
                cuisines=list(row.cuisines or []),
                food_preference=row.food_preference,
                phone_number=row.phone_number,
                opening_hours=row.opening_hours,
                photo_refs=list(row.photo_refs or []),
                google_maps_uri=row.google_maps_uri,
                attribution=row.attribution,
                data_source=row.data_source,
            )
        except SQLAlchemyError:
            self._db.rollback()
            return None

    def _upsert_cache(self, place: RestaurantPlaceData) -> None:
        if self._db is None:
            return
        try:
            now = datetime.now(timezone.utc)
            expires_at = now + timedelta(hours=self._settings.cache_ttl_hours)
            point_wkt = f"SRID=4326;POINT({place.longitude} {place.latitude})"
            existing = self._db.execute(
                select(RestaurantCache).where(RestaurantCache.google_place_id == place.place_id)
            ).scalar_one_or_none()
            if existing is None:
                existing = RestaurantCache(
                    google_place_id=place.place_id,
                    name=place.name,
                    address=place.address,
                    latitude=place.latitude,
                    longitude=place.longitude,
                    location_geom=point_wkt,
                    rating=place.rating,
                    review_count=place.review_count,
                    price_level=place.price_level,
                    cuisines=place.cuisines,
                    food_preference=place.food_preference,
                    phone_number=place.phone_number,
                    opening_hours=place.opening_hours,
                    photo_refs=place.photo_refs,
                    google_maps_uri=place.google_maps_uri,
                    attribution=place.attribution,
                    data_source=place.data_source,
                    fetched_at=now,
                    expires_at=expires_at,
                )
                self._db.add(existing)
            else:
                existing.name = place.name
                existing.address = place.address
                existing.latitude = place.latitude
                existing.longitude = place.longitude
                existing.location_geom = point_wkt
                existing.rating = place.rating
                existing.review_count = place.review_count
                existing.price_level = place.price_level
                existing.cuisines = place.cuisines
                existing.food_preference = place.food_preference
                existing.phone_number = place.phone_number
                existing.opening_hours = place.opening_hours
                existing.photo_refs = place.photo_refs
                existing.google_maps_uri = place.google_maps_uri
                existing.attribution = place.attribution
                existing.data_source = place.data_source
                existing.fetched_at = now
                existing.expires_at = expires_at
            self._db.commit()
        except SQLAlchemyError:
            self._db.rollback()
