from app.integrations.providers import RestaurantPlaceData
from app.services.detour_service import DetourService
from app.services.ranking_service import filter_restaurants, sort_restaurants
from app.services.restaurant_service import DiscoveredRestaurant
from app.services.route_service import StoredRoute
from app.utils.polyline import GeoPoint


def _sample_items() -> list[DiscoveredRestaurant]:
    return [
        DiscoveredRestaurant(
            place=RestaurantPlaceData(
                place_id="r1",
                name="Veg Stop",
                address=None,
                latitude=12.6,
                longitude=77.1,
                rating=4.5,
                price_level=1,
                cuisines=["South Indian", "Vegetarian"],
                food_preference="vegetarian",
            ),
            distance_to_route_meters=800,
            detour_distance_meters=2000,
            detour_duration_seconds=300,
            detour_status="available",
        ),
        DiscoveredRestaurant(
            place=RestaurantPlaceData(
                place_id="r2",
                name="Biryani Hub",
                address=None,
                latitude=12.5,
                longitude=77.0,
                rating=4.0,
                price_level=2,
                cuisines=["Biryani", "North Indian"],
                food_preference="non_vegetarian",
            ),
            distance_to_route_meters=300,
            detour_distance_meters=900,
            detour_duration_seconds=180,
            detour_status="available",
        ),
        DiscoveredRestaurant(
            place=RestaurantPlaceData(
                place_id="r3",
                name="Mystery Diner",
                address=None,
                latitude=12.4,
                longitude=76.9,
                rating=None,
                price_level=None,
                cuisines=["Cafe"],
                food_preference="unknown",
            ),
            distance_to_route_meters=500,
            detour_distance_meters=None,
            detour_duration_seconds=None,
            detour_status="unavailable",
        ),
    ]


def test_filter_multiple_criteria_and_unknown_dietary():
    items = _sample_items()
    veg_only = filter_restaurants(items, food_preference="vegetarian")
    assert [i.place.place_id for i in veg_only] == ["r1"]

    high_rated = filter_restaurants(items, min_rating=4.2)
    assert [i.place.place_id for i in high_rated] == ["r1"]

    price_two = filter_restaurants(items, price_levels=[2])
    assert [i.place.place_id for i in price_two] == ["r2"]

    cuisine_match = filter_restaurants(items, cuisine="south")
    assert [i.place.place_id for i in cuisine_match] == ["r1"]

    # Clearing filters restores original list without mutating input
    unfiltered = filter_restaurants(items)
    assert len(unfiltered) == 3
    assert len(items) == 3


def test_sort_handles_missing_values_and_does_not_mutate():
    items = _sample_items()
    original_ids = [i.place.place_id for i in items]

    by_rating = sort_restaurants(items, sort_by="rating")
    assert [i.place.place_id for i in by_rating] == ["r1", "r2", "r3"]

    by_detour_time = sort_restaurants(items, sort_by="detour_time")
    assert [i.place.place_id for i in by_detour_time] == ["r2", "r1", "r3"]

    by_detour_dist = sort_restaurants(items, sort_by="detour_distance")
    assert [i.place.place_id for i in by_detour_dist] == ["r2", "r1", "r3"]

    by_route_dist = sort_restaurants(items, sort_by="distance_to_route")
    assert [i.place.place_id for i in by_route_dist] == ["r2", "r3", "r1"]

    assert [i.place.place_id for i in items] == original_ids


def test_detour_service_caches_clamps_and_isolates_failures():
    from datetime import datetime, timezone

    calls = 0

    class FakeRoutesProvider:
        def compute_route(self, origin, destination, travel_mode="DRIVE", intermediates=None):
            nonlocal calls
            calls += 1
            if intermediates and abs(intermediates[0].latitude - 12.5) < 0.01:
                raise RuntimeError("Upstream failure for r2")
            # Return slightly shorter route to verify non-negative clamping
            class _R:
                distance_meters = 99_500
                duration_seconds = 4_900
                encoded_polyline = ""
                data_source = "mock"
            return _R()

    route = StoredRoute(
        route_id="route-test-1",
        origin=GeoPoint(12.9716, 77.5946),
        destination=GeoPoint(12.2958, 76.6394),
        travel_mode="DRIVE",
        distance_meters=100_000,
        duration_seconds=5_000,
        encoded_polyline="",
        data_source="mock",
        created_at=datetime.now(timezone.utc),
    )
    items = _sample_items()[:2]
    service = DetourService(routes_provider=FakeRoutesProvider())

    first = service.enrich_with_detours(route=route, restaurants=items, max_calculations=10)
    assert first[0].detour_status == "available"
    assert first[0].detour_distance_meters == 0
    assert first[0].detour_duration_seconds == 0
    assert first[1].detour_status == "unavailable"
    assert first[1].detour_distance_meters is None
    assert calls == 2

    # Second call hits cache — zero additional provider calls
    second = service.enrich_with_detours(route=route, restaurants=items, max_calculations=10)
    assert len(second) == 2
    assert calls == 2
