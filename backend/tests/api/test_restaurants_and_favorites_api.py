def _create_route(client) -> str:
    resp = client.post(
        "/api/v1/routes",
        json={
            "origin": {"latitude": 12.9716, "longitude": 77.5946},
            "destination": {"latitude": 12.2958, "longitude": 76.6394},
            "travel_mode": "DRIVE",
        },
    )
    assert resp.status_code == 200
    return resp.json()["route_id"]


def test_discover_restaurants_along_route_dedupes_and_filters_corridor(client):
    route_id = _create_route(client)
    resp = client.get("/api/v1/restaurants/along-route", params={"route_id": route_id, "radius_km": 5.0})
    assert resp.status_code == 200
    body = resp.json()
    assert body["data_source"] == "mock"
    ids = [r["place_id"] for r in body["restaurants"]]
    # Deduplicated
    assert len(ids) == len(set(ids))
    # Far off-route restaurant (>20km away) must be excluded
    assert "mock_rest_far_outside" not in ids
    # Mid-route restaurants should be discovered
    assert "mock_rest_maddur_tiffanys" in ids
    assert "mock_rest_kamat_lokaruchi" in ids
    # Every returned restaurant has non-negative distance to route & detour when available
    for r in body["restaurants"]:
        assert r["distance_to_route_meters"] <= 5000
        if r["detour_status"] == "available":
            assert r["detour_distance_meters"] >= 0
            assert r["detour_duration_seconds"] >= 0


def test_restaurants_along_route_filters_and_sorting(client):
    route_id = _create_route(client)
    veg_resp = client.get(
        "/api/v1/restaurants/along-route",
        params={"route_id": route_id, "food_preference": "vegetarian", "sort_by": "rating"},
    )
    assert veg_resp.status_code == 200
    veg_items = veg_resp.json()["restaurants"]
    assert len(veg_items) >= 1
    assert all(r["food_preference"] == "vegetarian" for r in veg_items)
    ratings = [r["rating"] for r in veg_items if r["rating"] is not None]
    assert ratings == sorted(ratings, reverse=True)


def test_restaurant_details_and_photo_proxy(client):
    details = client.get("/api/v1/restaurants/mock_rest_kamat_lokaruchi")
    assert details.status_code == 200
    body = details.json()
    assert body["name"] == "Kamat Lokaruchi (Sample)"
    assert body["photo_urls"]
    photo_resp = client.get(body["photo_urls"][0])
    assert photo_resp.status_code == 200
    assert photo_resp.headers["content-type"] == "image/png"


def test_restaurant_details_missing_optional_fields(client):
    details = client.get("/api/v1/restaurants/mock_rest_missing_rating")
    assert details.status_code == 200
    body = details.json()
    assert body["rating"] is None
    assert body["price_level"] is None
    assert body["food_preference"] == "unknown"


def test_restaurant_details_not_found(client):
    resp = client.get("/api/v1/restaurants/unknown_place_xyz")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "RESTAURANT_NOT_FOUND"


def test_favorites_crud_and_duplicate_prevention(client):
    headers = {"X-Session-Id": "session-abc-123"}

    # Missing session header rejected
    missing = client.get("/api/v1/favorites")
    assert missing.status_code == 400
    assert missing.json()["error"]["code"] == "MISSING_SESSION_ID"

    # Add favorite
    add1 = client.post("/api/v1/favorites", json={"place_id": "mock_rest_maddur_tiffanys"}, headers=headers)
    assert add1.status_code == 200
    assert add1.json()["already_favorited"] is False

    # Add duplicate — idempotent
    add2 = client.post("/api/v1/favorites", json={"place_id": "mock_rest_maddur_tiffanys"}, headers=headers)
    assert add2.status_code == 200
    assert add2.json()["already_favorited"] is True

    # List returns 1 entry with enriched details
    listing = client.get("/api/v1/favorites", headers=headers)
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    assert listing.json()["favorites"][0]["restaurant"]["name"] == "Maddur Tiffany's (Sample)"

    # Delete removes entry
    delete = client.delete("/api/v1/favorites/mock_rest_maddur_tiffanys", headers=headers)
    assert delete.status_code == 204

    # Deleting again returns 404
    delete_again = client.delete("/api/v1/favorites/mock_rest_maddur_tiffanys", headers=headers)
    assert delete_again.status_code == 404

    # List is now empty
    empty = client.get("/api/v1/favorites", headers=headers)
    assert empty.status_code == 200
    assert empty.json()["total"] == 0
