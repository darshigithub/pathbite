from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import get_db
from app.integrations.factory import get_places_provider, get_routes_provider
from app.integrations.providers import PlacesProvider, RoutesProvider
from app.schemas.restaurant import (
    RestaurantDetailsResponse,
    RestaurantsAlongRouteResponse,
    RestaurantSummary,
    SortOption,
)
from app.services.detour_service import DetourService
from app.services.ranking_service import filter_restaurants, sort_restaurants
from app.services.restaurant_service import RestaurantService, build_photo_proxy_urls
from app.services.route_service import RouteService

router = APIRouter(prefix="/restaurants", tags=["restaurants"])


@router.get("/along-route", response_model=RestaurantsAlongRouteResponse)
def get_restaurants_along_route(
    route_id: str = Query(..., description="Route ID returned by POST /api/v1/routes"),
    radius_km: float = Query(default=5.0, ge=0.5, le=25.0),
    min_rating: float | None = Query(default=None, ge=0.0, le=5.0),
    price_level: list[int] | None = Query(default=None),
    cuisine: str | None = Query(default=None, max_length=100),
    food_preference: str | None = Query(default=None, pattern="^(vegetarian|non_vegetarian|any)$"),
    sort_by: SortOption = Query(default="distance_to_route"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
    routes_provider: RoutesProvider = Depends(get_routes_provider),
    places_provider: PlacesProvider = Depends(get_places_provider),
) -> RestaurantsAlongRouteResponse:
    settings = get_settings()
    route_service = RouteService(routes_provider=routes_provider, db=db)
    route = route_service.get_route(route_id)

    restaurant_service = RestaurantService(places_provider=places_provider, db=db, settings=settings)
    discovered, data_source = restaurant_service.discover_along_route(
        route=route,
        radius_km=radius_km,
        max_results=settings.max_restaurant_results,
    )

    detour_service = DetourService(routes_provider=routes_provider, db=db, settings=settings)
    with_detours = detour_service.enrich_with_detours(route=route, restaurants=discovered)

    filtered = filter_restaurants(
        with_detours,
        min_rating=min_rating,
        price_levels=price_level,
        cuisine=cuisine,
        food_preference=food_preference,
    )
    ordered = sort_restaurants(filtered, sort_by=sort_by)

    total = len(ordered)
    start = (page - 1) * limit
    end = start + limit
    page_items = ordered[start:end]

    summaries = [
        RestaurantSummary(
            place_id=item.place.place_id,
            name=item.place.name,
            address=item.place.address,
            latitude=item.place.latitude,
            longitude=item.place.longitude,
            rating=item.place.rating,
            review_count=item.place.review_count,
            price_level=item.place.price_level,
            cuisines=item.place.cuisines,
            food_preference=item.place.food_preference
            if item.place.food_preference in {"vegetarian", "non_vegetarian", "unknown"}
            else "unknown",
            distance_to_route_meters=item.distance_to_route_meters,
            detour_distance_meters=item.detour_distance_meters,
            detour_duration_seconds=item.detour_duration_seconds,
            detour_status=item.detour_status
            if item.detour_status in {"available", "unavailable", "skipped"}
            else "skipped",
            photo_urls=build_photo_proxy_urls(item.place.photo_refs, settings.api_v1_prefix),
            attribution=item.place.attribution,
        )
        for item in page_items
    ]

    return RestaurantsAlongRouteResponse(
        route_id=route.route_id,
        radius_km=radius_km,
        total=total,
        page=page,
        limit=limit,
        data_source=data_source,
        restaurants=summaries,
    )


@router.get("/photos/{photo_ref:path}")
def get_restaurant_photo(
    photo_ref: str,
    places_provider: PlacesProvider = Depends(get_places_provider),
) -> Response:
    media = places_provider.get_photo_media(photo_ref)
    return Response(
        content=media.content,
        media_type=media.content_type,
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get("/{place_id}", response_model=RestaurantDetailsResponse)
def get_restaurant_details(
    place_id: str,
    db: Session = Depends(get_db),
    places_provider: PlacesProvider = Depends(get_places_provider),
) -> RestaurantDetailsResponse:
    service = RestaurantService(places_provider=places_provider, db=db)
    return service.get_details(place_id)
