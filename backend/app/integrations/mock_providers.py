from app.core.errors import AppError
from app.integrations.providers import (
    ComputedRoute,
    PhotoMediaData,
    PlaceLocationData,
    PlaceSuggestionData,
    RestaurantPlaceData,
)
from app.utils.polyline import GeoPoint, encode_polyline, haversine_meters

# 1x1 transparent PNG bytes for mock photo proxy
_MOCK_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\rIDATx\x9cc`\x00\x00\x00"
    b"\x02\x00\x01\xe2!\xbc3\x00\x00\x00\x00IEND\xaeB`\x82"
)

_MOCK_LOCATIONS: list[PlaceLocationData] = [
    PlaceLocationData(
        place_id="mock_loc_bengaluru",
        name="Bengaluru",
        address="Bengaluru, Karnataka, India",
        latitude=12.9716,
        longitude=77.5946,
        data_source="mock",
    ),
    PlaceLocationData(
        place_id="mock_loc_mysuru",
        name="Mysuru",
        address="Mysuru, Karnataka, India",
        latitude=12.2958,
        longitude=76.6394,
        data_source="mock",
    ),
    PlaceLocationData(
        place_id="mock_loc_ramanagara",
        name="Ramanagara",
        address="Ramanagara, Karnataka, India",
        latitude=12.7159,
        longitude=77.2812,
        data_source="mock",
    ),
    PlaceLocationData(
        place_id="mock_loc_maddur",
        name="Maddur",
        address="Maddur, Karnataka, India",
        latitude=12.5847,
        longitude=77.0436,
        data_source="mock",
    ),
    PlaceLocationData(
        place_id="mock_loc_mandya",
        name="Mandya",
        address="Mandya, Karnataka, India",
        latitude=12.5218,
        longitude=76.8951,
        data_source="mock",
    ),
    PlaceLocationData(
        place_id="mock_loc_chennai",
        name="Chennai",
        address="Chennai, Tamil Nadu, India",
        latitude=13.0827,
        longitude=80.2707,
        data_source="mock",
    ),
    PlaceLocationData(
        place_id="mock_loc_hyderabad",
        name="Hyderabad",
        address="Hyderabad, Telangana, India",
        latitude=17.3850,
        longitude=78.4867,
        data_source="mock",
    ),
]

_MOCK_RESTAURANTS: list[RestaurantPlaceData] = [
    RestaurantPlaceData(
        place_id="mock_rest_kamat_lokaruchi",
        name="Kamat Lokaruchi (Sample)",
        address="NH 275, Ramanagara, Karnataka",
        latitude=12.7235,
        longitude=77.2910,
        rating=4.3,
        review_count=1840,
        price_level=2,
        cuisines=["South Indian", "Vegetarian"],
        food_preference="vegetarian",
        phone_number="+91 80 0000 1001",
        opening_hours=["Mon-Sun: 7:00 AM - 10:30 PM"],
        photo_refs=["mock_photo_1"],
        google_maps_uri="https://www.google.com/maps/search/?api=1&query=12.7235,77.2910",
        attribution="Mock data for local development",
        data_source="mock",
    ),
    RestaurantPlaceData(
        place_id="mock_rest_maddur_tiffanys",
        name="Maddur Tiffany's (Sample)",
        address="Bengaluru-Mysuru Highway, Maddur, Karnataka",
        latitude=12.5890,
        longitude=77.0520,
        rating=4.5,
        review_count=3200,
        price_level=1,
        cuisines=["South Indian", "Fast Food"],
        food_preference="vegetarian",
        phone_number="+91 80 0000 1002",
        opening_hours=["Mon-Sun: 6:30 AM - 9:30 PM"],
        photo_refs=["mock_photo_2"],
        google_maps_uri="https://www.google.com/maps/search/?api=1&query=12.5890,77.0520",
        attribution="Mock data for local development",
        data_source="mock",
    ),
    RestaurantPlaceData(
        place_id="mock_rest_highway_spice",
        name="Highway Spice Kitchen (Sample)",
        address="Mandya Bypass Rd, Mandya, Karnataka",
        latitude=12.5320,
        longitude=76.9040,
        rating=4.1,
        review_count=620,
        price_level=2,
        cuisines=["North Indian", "Biryani"],
        food_preference="non_vegetarian",
        phone_number="+91 80 0000 1003",
        opening_hours=["Mon-Sun: 11:00 AM - 11:00 PM"],
        photo_refs=["mock_photo_3"],
        google_maps_uri="https://www.google.com/maps/search/?api=1&query=12.5320,76.9040",
        attribution="Mock data for local development",
        data_source="mock",
    ),
    RestaurantPlaceData(
        place_id="mock_rest_srirangapatna_cafe",
        name="Riverbend Highway Cafe (Sample)",
        address="Near Srirangapatna Junction, Karnataka",
        latitude=12.4260,
        longitude=76.6980,
        rating=3.9,
        review_count=210,
        price_level=2,
        cuisines=["Cafe", "Continental"],
        food_preference="unknown",
        phone_number=None,
        opening_hours=None,
        photo_refs=[],
        google_maps_uri="https://www.google.com/maps/search/?api=1&query=12.4260,76.6980",
        attribution="Mock data for local development",
        data_source="mock",
    ),
    RestaurantPlaceData(
        place_id="mock_rest_breezy_dhaba",
        name="Breezy Dhaba (Sample)",
        address="Channapatna Main Rd, Karnataka",
        latitude=12.6520,
        longitude=77.2040,
        rating=4.6,
        review_count=910,
        price_level=3,
        cuisines=["North Indian", "Tandoor"],
        food_preference="unknown",
        phone_number="+91 80 0000 1005",
        opening_hours=["Mon-Sun: 12:00 PM - 11:30 PM"],
        photo_refs=["mock_photo_5"],
        google_maps_uri="https://www.google.com/maps/search/?api=1&query=12.6520,77.2040",
        attribution="Mock data for local development",
        data_source="mock",
    ),
    RestaurantPlaceData(
        place_id="mock_rest_missing_rating",
        name="New Roadside Diner (Sample)",
        address="Near Bidadi Toll Plaza, Karnataka",
        latitude=12.7960,
        longitude=77.3830,
        rating=None,
        review_count=None,
        price_level=None,
        cuisines=["Restaurant"],
        food_preference="unknown",
        phone_number=None,
        opening_hours=None,
        photo_refs=[],
        google_maps_uri="https://www.google.com/maps/search/?api=1&query=12.7960,77.3830",
        attribution="Mock data for local development",
        data_source="mock",
    ),
    RestaurantPlaceData(
        place_id="mock_rest_far_outside",
        name="Far Off-Route Bistro (Sample)",
        address="30km Off Corridor, Karnataka",
        latitude=12.9000,
        longitude=76.9000,
        rating=4.9,
        review_count=500,
        price_level=3,
        cuisines=["Italian"],
        food_preference="vegetarian",
        phone_number=None,
        opening_hours=None,
        photo_refs=[],
        google_maps_uri=None,
        attribution="Mock data for local development",
        data_source="mock",
    ),
]


def _interpolate_points(a: GeoPoint, b: GeoPoint, steps: int = 6) -> list[GeoPoint]:
    return [
        GeoPoint(
            latitude=a.latitude + (b.latitude - a.latitude) * (i / steps),
            longitude=a.longitude + (b.longitude - a.longitude) * (i / steps),
        )
        for i in range(steps + 1)
    ]


class MockRoutesProvider:
    """Deterministic mock Routes API provider for local development and tests."""

    def compute_route(
        self,
        origin: GeoPoint,
        destination: GeoPoint,
        travel_mode: str = "DRIVE",
        intermediates: list[GeoPoint] | None = None,
    ) -> ComputedRoute:
        waypoints = [origin, *(intermediates or []), destination]
        polyline_points: list[GeoPoint] = []
        total_straight_meters = 0.0

        for i in range(len(waypoints) - 1):
            a = waypoints[i]
            b = waypoints[i + 1]
            total_straight_meters += haversine_meters(a, b)
            seg = _interpolate_points(a, b, steps=6)
            if i > 0:
                seg = seg[1:]
            polyline_points.extend(seg)

        # Simulate realistic road factor (~1.18x straight-line distance, ~52 km/h average)
        distance_meters = int(round(total_straight_meters * 1.18))
        duration_seconds = int(round(distance_meters / 14.4)) if distance_meters > 0 else 0

        return ComputedRoute(
            distance_meters=distance_meters,
            duration_seconds=duration_seconds,
            encoded_polyline=encode_polyline(polyline_points),
            data_source="mock",
        )


class MockPlacesProvider:
    """Deterministic mock Places API provider for local development and tests."""

    def autocomplete(
        self,
        query: str,
        session_token: str | None = None,
    ) -> tuple[list[PlaceSuggestionData], str]:
        normalized = query.strip().lower()
        if not normalized:
            return [], "mock"

        matches = [
            PlaceSuggestionData(
                place_id=loc.place_id,
                main_text=loc.name,
                secondary_text=loc.address,
                description=loc.address or loc.name,
            )
            for loc in _MOCK_LOCATIONS
            if normalized in loc.name.lower() or (loc.address and normalized in loc.address.lower())
        ]
        return matches, "mock"

    def get_location_details(
        self,
        place_id: str,
        session_token: str | None = None,
    ) -> PlaceLocationData:
        for loc in _MOCK_LOCATIONS:
            if loc.place_id == place_id:
                return loc
        raise AppError(
            code="LOCATION_NOT_FOUND",
            message=f"Location '{place_id}' was not found.",
            status_code=404,
        )

    def search_restaurants_nearby(
        self,
        center: GeoPoint,
        radius_meters: float,
        max_results: int = 20,
    ) -> list[RestaurantPlaceData]:
        results: list[RestaurantPlaceData] = []
        for restaurant in _MOCK_RESTAURANTS:
            pt = GeoPoint(latitude=restaurant.latitude, longitude=restaurant.longitude)
            if haversine_meters(center, pt) <= radius_meters:
                results.append(restaurant)
            if len(results) >= max_results:
                break
        return results

    def get_restaurant_details(self, place_id: str) -> RestaurantPlaceData:
        for restaurant in _MOCK_RESTAURANTS:
            if restaurant.place_id == place_id:
                return restaurant
        raise AppError(
            code="RESTAURANT_NOT_FOUND",
            message=f"Restaurant '{place_id}' was not found.",
            status_code=404,
        )

    def get_photo_media(self, photo_ref: str) -> PhotoMediaData:
        if not photo_ref.startswith("mock_photo_"):
            raise AppError(
                code="PHOTO_NOT_FOUND",
                message="Requested photo was not found.",
                status_code=404,
            )
        return PhotoMediaData(content=_MOCK_PNG_BYTES, content_type="image/png")
