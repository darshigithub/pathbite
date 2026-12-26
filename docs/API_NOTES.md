# RouteBite AI – API & Integration Notes

## Standard Error Format

All errors return a consistent JSON envelope:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable explanation.",
    "details": null
  }
}
```

## Key Design Decisions

1. **Location Search Proxy (`/api/v1/locations/*`)**  
   Added so the mobile app never holds or embeds a Google API key (NFR-002).
2. **Photo Media Proxy (`/api/v1/restaurants/photos/{photo_ref}`)**  
   Streams photo bytes through the backend so raw Google Places URLs with `?key=...` are never exposed to mobile clients.
3. **Dietary Classification (`food_preference`)**  
   Mapped strictly from Google Places `servesVegetarianFood`:
   - `true` → `"vegetarian"`
   - `false` → `"non_vegetarian"`
   - omitted/unknown → `"unknown"`  
   When a user actively filters for `vegetarian` or `non_vegetarian`, `"unknown"` restaurants are excluded rather than guessed.
4. **Detour Calculation Cap & Caching**  
   Computes actual driving detours `max(0, alt - base)` via `RoutesProvider` using `intermediates`. Results are cached per `(route_id, google_place_id)` with a configurable TTL (`CACHE_TTL_HOURS`, default 24h) and capped per request (`MAX_DETOUR_CALCULATIONS`, default 20). Restaurants beyond the cap have `detour_status: "skipped"`; failed detour calls have `detour_status: "unavailable"` without hiding the restaurant.
5. **Favorites Session Scoping**  
   Lightweight anonymous identity via `X-Session-Id` header (UUID generated and stored on device in `AsyncStorage`). `POST /api/v1/favorites` is idempotent and returns `200 OK` with `already_favorited: true` on duplicates.
6. **Google Maps Platform Data Storage**  
   - Long-term persistence: `google_place_id` in `favorites`.
   - Short-lived TTL cache: `restaurant_cache` and `detour_cache` (`expires_at`), always retaining provider attribution strings.
