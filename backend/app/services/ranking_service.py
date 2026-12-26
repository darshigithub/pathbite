from app.services.restaurant_service import DiscoveredRestaurant


def filter_restaurants(
    items: list[DiscoveredRestaurant],
    min_rating: float | None = None,
    price_levels: list[int] | None = None,
    cuisine: str | None = None,
    food_preference: str | None = None,
) -> list[DiscoveredRestaurant]:
    """Return a new list of restaurants matching all active filters (never mutates input)."""
    cuisine_lower = cuisine.strip().lower() if cuisine and cuisine.strip() else None
    pref_lower = food_preference.strip().lower() if food_preference and food_preference.strip() else None
    if pref_lower == "any":
        pref_lower = None
    allowed_prices = set(price_levels) if price_levels else None

    result: list[DiscoveredRestaurant] = []
    for item in items:
        place = item.place

        if min_rating is not None:
            if place.rating is None or place.rating < min_rating:
                continue

        if allowed_prices is not None:
            if place.price_level is None or place.price_level not in allowed_prices:
                continue

        if cuisine_lower is not None:
            if not any(cuisine_lower in c.lower() for c in place.cuisines):
                continue

        if pref_lower in {"vegetarian", "non_vegetarian"}:
            # Never fabricate classification: exclude "unknown" when explicitly filtering.
            if place.food_preference != pref_lower:
                continue

        result.append(item)

    return result


def sort_restaurants(
    items: list[DiscoveredRestaurant],
    sort_by: str | None = None,
) -> list[DiscoveredRestaurant]:
    """Return a new sorted list of restaurants with safe handling for missing values."""
    if sort_by == "rating":
        return sorted(
            items,
            key=lambda item: (item.place.rating is None, -(item.place.rating or 0.0), item.distance_to_route_meters),
        )
    if sort_by == "detour_time":
        return sorted(
            items,
            key=lambda item: (
                item.detour_duration_seconds is None,
                item.detour_duration_seconds if item.detour_duration_seconds is not None else float("inf"),
                item.distance_to_route_meters,
            ),
        )
    if sort_by == "detour_distance":
        return sorted(
            items,
            key=lambda item: (
                item.detour_distance_meters is None,
                item.detour_distance_meters if item.detour_distance_meters is not None else float("inf"),
                item.distance_to_route_meters,
            ),
        )
    # Default: nearest to route
    return sorted(items, key=lambda item: item.distance_to_route_meters)
