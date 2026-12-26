import uuid
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.integrations.providers import RoutesProvider
from app.models.detour_cache import DetourCache
from app.services.restaurant_service import DiscoveredRestaurant
from app.services.route_service import StoredRoute
from app.utils.polyline import GeoPoint


@dataclass(frozen=True)
class DetourResult:
    detour_distance_meters: int | None
    detour_duration_seconds: int | None
    status: str  # "available" | "unavailable" | "skipped"


# Process-local fallback cache used when PostgreSQL is unavailable.
_FALLBACK_DETOUR_CACHE: dict[tuple[str, str], DetourResult] = {}


def clear_fallback_detour_cache() -> None:
    _FALLBACK_DETOUR_CACHE.clear()


class DetourService:
    def __init__(
        self,
        routes_provider: RoutesProvider,
        db: Session | None = None,
        settings: Settings | None = None,
    ) -> None:
        self._routes_provider = routes_provider
        self._db = db
        self._settings = settings or get_settings()

    def enrich_with_detours(
        self,
        route: StoredRoute,
        restaurants: list[DiscoveredRestaurant],
        max_calculations: int | None = None,
    ) -> list[DiscoveredRestaurant]:
        """Compute road-based detours without mutating the input list."""
        cap = (
            max_calculations
            if max_calculations is not None
            else self._settings.max_detour_calculations
        )
        enriched: list[DiscoveredRestaurant] = []
        computed_count = 0

        for item in restaurants:
            cached = self._get_cached(route.route_id, item.place.place_id)
            if cached is not None:
                enriched.append(
                    replace(
                        item,
                        detour_distance_meters=cached.detour_distance_meters,
                        detour_duration_seconds=cached.detour_duration_seconds,
                        detour_status=cached.status,
                    )
                )
                continue

            if computed_count >= cap:
                enriched.append(
                    replace(
                        item,
                        detour_distance_meters=None,
                        detour_duration_seconds=None,
                        detour_status="skipped",
                    )
                )
                continue

            computed_count += 1
            result = self._calculate_single_detour(route, item.place.place_id, item.place.latitude, item.place.longitude)
            self._store_cached(route.route_id, item.place.place_id, result)
            enriched.append(
                replace(
                    item,
                    detour_distance_meters=result.detour_distance_meters,
                    detour_duration_seconds=result.detour_duration_seconds,
                    detour_status=result.status,
                )
            )

        return enriched

    def _calculate_single_detour(
        self,
        route: StoredRoute,
        place_id: str,
        lat: float,
        lng: float,
    ) -> DetourResult:
        try:
            alt_route = self._routes_provider.compute_route(
                origin=route.origin,
                destination=route.destination,
                travel_mode=route.travel_mode,
                intermediates=[GeoPoint(latitude=lat, longitude=lng)],
            )
            detour_distance = max(0, alt_route.distance_meters - route.distance_meters)
            detour_duration = max(0, alt_route.duration_seconds - route.duration_seconds)
            return DetourResult(
                detour_distance_meters=detour_distance,
                detour_duration_seconds=detour_duration,
                status="available",
            )
        except Exception:
            # Per FR-006: a single failed detour calculation must not prevent other restaurants from displaying.
            return DetourResult(
                detour_distance_meters=None,
                detour_duration_seconds=None,
                status="unavailable",
            )

    def _get_cached(self, route_id: str, place_id: str) -> DetourResult | None:
        if self._db is not None:
            try:
                parsed_route_id = uuid.UUID(route_id)
                now = datetime.now(timezone.utc)
                row = self._db.execute(
                    select(DetourCache).where(
                        DetourCache.route_id == parsed_route_id,
                        DetourCache.google_place_id == place_id,
                        DetourCache.expires_at > now,
                    )
                ).scalar_one_or_none()
                if row is not None:
                    return DetourResult(
                        detour_distance_meters=row.detour_distance_meters,
                        detour_duration_seconds=row.detour_duration_seconds,
                        status=row.status,
                    )
            except (ValueError, SQLAlchemyError):
                self._db.rollback()

        return _FALLBACK_DETOUR_CACHE.get((route_id, place_id))

    def _store_cached(self, route_id: str, place_id: str, result: DetourResult) -> None:
        persisted = False
        if self._db is not None:
            try:
                parsed_route_id = uuid.UUID(route_id)
                now = datetime.now(timezone.utc)
                expires_at = now + timedelta(hours=self._settings.cache_ttl_hours)
                existing = self._db.execute(
                    select(DetourCache).where(
                        DetourCache.route_id == parsed_route_id,
                        DetourCache.google_place_id == place_id,
                    )
                ).scalar_one_or_none()
                if existing is None:
                    existing = DetourCache(
                        route_id=parsed_route_id,
                        google_place_id=place_id,
                        detour_distance_meters=result.detour_distance_meters,
                        detour_duration_seconds=result.detour_duration_seconds,
                        status=result.status,
                        fetched_at=now,
                        expires_at=expires_at,
                    )
                    self._db.add(existing)
                else:
                    existing.detour_distance_meters = result.detour_distance_meters
                    existing.detour_duration_seconds = result.detour_duration_seconds
                    existing.status = result.status
                    existing.fetched_at = now
                    existing.expires_at = expires_at
                self._db.commit()
                persisted = True
            except (ValueError, SQLAlchemyError):
                self._db.rollback()

        if not persisted:
            _FALLBACK_DETOUR_CACHE[(route_id, place_id)] = result
