import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.integrations.providers import RoutesProvider
from app.models.route_search import RouteSearch
from app.schemas.route import Coordinates, RouteRequest, RouteResponse
from app.utils.polyline import GeoPoint, decode_polyline, points_to_wkt_linestring


@dataclass(frozen=True)
class StoredRoute:
    route_id: str
    origin: GeoPoint
    destination: GeoPoint
    travel_mode: str
    distance_meters: int
    duration_seconds: int
    encoded_polyline: str
    data_source: str
    created_at: datetime


# Process-local fallback store used ONLY when PostgreSQL is unavailable in mock dev/test mode.
_FALLBACK_ROUTES: dict[str, StoredRoute] = {}


def clear_fallback_routes() -> None:
    _FALLBACK_ROUTES.clear()


class RouteService:
    def __init__(self, routes_provider: RoutesProvider, db: Session | None = None) -> None:
        self._routes_provider = routes_provider
        self._db = db

    def calculate_and_store_route(self, request: RouteRequest) -> RouteResponse:
        origin = GeoPoint(latitude=request.origin.latitude, longitude=request.origin.longitude)
        destination = GeoPoint(
            latitude=request.destination.latitude,
            longitude=request.destination.longitude,
        )

        computed = self._routes_provider.compute_route(
            origin=origin,
            destination=destination,
            travel_mode=request.travel_mode,
        )

        route_uuid = uuid.uuid4()
        route_id = str(route_uuid)
        stored = StoredRoute(
            route_id=route_id,
            origin=origin,
            destination=destination,
            travel_mode=request.travel_mode,
            distance_meters=computed.distance_meters,
            duration_seconds=computed.duration_seconds,
            encoded_polyline=computed.encoded_polyline,
            data_source=computed.data_source,
            created_at=datetime.now(timezone.utc),
        )

        persisted = False
        if self._db is not None:
            try:
                points = decode_polyline(computed.encoded_polyline)
                wkt = f"SRID=4326;{points_to_wkt_linestring(points)}" if len(points) >= 2 else None
                entity = RouteSearch(
                    id=route_uuid,
                    origin_latitude=origin.latitude,
                    origin_longitude=origin.longitude,
                    destination_latitude=destination.latitude,
                    destination_longitude=destination.longitude,
                    travel_mode=request.travel_mode,
                    distance_meters=computed.distance_meters,
                    duration_seconds=computed.duration_seconds,
                    encoded_polyline=computed.encoded_polyline,
                    route_geom=wkt,
                    data_source=computed.data_source,
                    created_at=stored.created_at,
                )
                self._db.add(entity)
                self._db.commit()
                persisted = True
            except SQLAlchemyError:
                self._db.rollback()
                persisted = False

        if not persisted:
            _FALLBACK_ROUTES[route_id] = stored

        return RouteResponse(
            route_id=route_id,
            origin=request.origin,
            destination=request.destination,
            travel_mode=request.travel_mode,
            distance_meters=computed.distance_meters,
            duration_seconds=computed.duration_seconds,
            encoded_polyline=computed.encoded_polyline,
            data_source=computed.data_source,
        )

    def get_route(self, route_id: str) -> StoredRoute:
        if self._db is not None:
            try:
                parsed = uuid.UUID(route_id)
                entity = self._db.get(RouteSearch, parsed)
                if entity is not None:
                    return StoredRoute(
                        route_id=str(entity.id),
                        origin=GeoPoint(entity.origin_latitude, entity.origin_longitude),
                        destination=GeoPoint(entity.destination_latitude, entity.destination_longitude),
                        travel_mode=entity.travel_mode,
                        distance_meters=entity.distance_meters,
                        duration_seconds=entity.duration_seconds,
                        encoded_polyline=entity.encoded_polyline,
                        data_source=entity.data_source,
                        created_at=entity.created_at,
                    )
            except (ValueError, SQLAlchemyError):
                pass

        stored = _FALLBACK_ROUTES.get(route_id)
        if stored is not None:
            return stored

        raise AppError(
            code="ROUTE_NOT_FOUND",
            message=f"Route '{route_id}' was not found.",
            status_code=404,
        )

    def get_route_response(self, route_id: str) -> RouteResponse:
        stored = self.get_route(route_id)
        return RouteResponse(
            route_id=stored.route_id,
            origin=Coordinates(latitude=stored.origin.latitude, longitude=stored.origin.longitude),
            destination=Coordinates(
                latitude=stored.destination.latitude,
                longitude=stored.destination.longitude,
            ),
            travel_mode="DRIVE",
            distance_meters=stored.distance_meters,
            duration_seconds=stored.duration_seconds,
            encoded_polyline=stored.encoded_polyline,
            data_source=stored.data_source,
        )
