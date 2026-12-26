# RouteBite AI – Phase 1 Implementation Plan

**Source of Truth:** [PHASE_1_MVP_SPEC.md](file:///D:/pathbite/specs/PHASE_1_MVP_SPEC.md)  
**Status:** Draft — Pending Approval (No application code written yet)  
**Architecture Style:** Modular Monolith (FastAPI backend + Expo React Native mobile + PostgreSQL/PostGIS)

---

## 1. Workspace & Environment Analysis

### 1.1 Existing Workspace State
- Workspace root: `D:\pathbite`
- Existing files:
  - `specs/PHASE_1_MVP_SPEC.md` (762 lines)
- Existing application code: **None**
- Existing dependencies / package manifests / `.env` / CI configs: **None**
- Git repository: **Not initialized** (no `.git` directory)

### 1.2 Local Environment Snapshot
- Python: `3.13.7`
- Node.js: `v24.21.0`
- npm: `10.8.1`
- Docker: **Not found on PATH**
- PostgreSQL (`psql`): **Not found on PATH**

> **Environment Note:** Neither `docker` nor `psql` was detected on PATH. We should still provide `docker-compose.yml` for PostgreSQL + PostGIS (and document local Windows Postgres+PostGIS setup), and design automated unit/API tests so they run without requiring a live Postgres server while keeping full PostGIS integration tests ready once a DB is available.

### 1.3 Technical Gaps & Architectural Risks Identified

| # | Area | Gap / Risk | Impact | Proposed Mitigation |
|---|---|---|---|---|
| 1 | **FR-001 Location Autocomplete API** | Section 7 defines route/restaurant/favorites endpoints, but no backend endpoint for location search/autocomplete or place coordinate resolution. Putting Google Places SDK directly in mobile would expose an API key (violates NFR-002). | High | Add backend proxy endpoints `GET /api/v1/locations/autocomplete` and `GET /api/v1/locations/details/{place_id}` using Places API (New) and session tokens. |
| 2 | **FR-006 Detour API Cost & Latency** | Spec calls for actual `Origin → Restaurant → Destination` driving distance/duration for up to 50 restaurants. Doing 50 `computeRoutes` calls per search is slow and expensive. | High | Use a two-step strategy: (1) fast PostGIS straight-line/corridor pre-filtering + ranking, (2) compute real road detours via Google Routes API for a configurable cap (e.g., top `N=15–20` results per page) with DB caching in `detour_cache` and graceful `null` fallback for uncomputed/failed items. |
| 3 | **FR-004 Veg / Non-Veg Classification** | Google Places API (New) only exposes `servesVegetarianFood` on some venues and does not reliably provide a `non_vegetarian` boolean. | Medium | Map `servesVegetarianFood == true` → `"vegetarian"`; `servesVegetarianFood == false` → `"non_vegetarian"`; missing/omitted → `"unknown"`. Never fabricate classification. Filter `"vegetarian"` strictly to known-true unless user opts to include unknown. |
| 4 | **FR-007 Restaurant Photos & Key Safety** | Google Places photo media URLs require an API key parameter. Passing raw keyed URLs to mobile violates NFR-002. | Medium | Expose a backend proxy endpoint `GET /api/v1/restaurants/photos/{photo_name}` that fetches image bytes with the server-side key (or returns cached media/headers), never returning the API key to mobile. |
| 5 | **Section 8 Data Storage Compliance** | Google Maps Platform ToS restricts long-term persistence of Places/Routes content (aside from `place_id` and limited cached metadata with attribution). | High | Persist `google_place_id` long-term in `favorites`. Treat restaurant metadata and detour calculations as short-lived cached records (`fetched_at` / `expires_at` TTL) and store required Google attribution strings. Do not archive full Places payloads permanently. |
| 6 | **FR-009 Anonymous Favorites Identity** | No auth system in Phase 1; backend needs a lightweight way to scope favorites per device/install. | Low | Generate a stable UUID on mobile (`AsyncStorage` / `expo-secure-store`), send via `X-Session-Id` header, and enforce unique `(anonymous_session_id, google_place_id)` in PostgreSQL. |
| 7 | **FR-003 Corridor Geometry & Sampling** | Searching only origin/destination misses middle-route restaurants. | High | Decode route polyline into a PostGIS `LINESTRING` (SRID 4326). Sample overlapping search circles along the polyline (and/or use Places API (New) `searchAlongRoute` / `routingParameters`), deduplicate by `google_place_id`, then strictly filter with PostGIS `ST_DWithin(point::geography, route_geom::geography, radius_km * 1000)`. |
| 8 | **Mobile Maps in Expo (Dev Client vs Expo Go)** | `react-native-maps` requires Google Maps API key on Android builds and works with limitations in Expo Go depending on SDK version. | Medium | Configure `react-native-maps` cleanly with `app.config.ts` / env config, use polyline rendering, and note clearly in README which features work in Expo Go vs development build. |
| 9 | **Local PostgreSQL + PostGIS** | Windows local setups often lack PostGIS pre-installed. | Medium | Provide `docker-compose.yml` running `postgis/postgis:16-3.4` for consistent local development; also support SQLite-free pure unit tests (mocked repositories/providers) + Postgres/PostGIS integration tests. |
| 10 | **Google API Version Alignment** | Legacy Places API vs Places API (New) and legacy Directions API vs Routes API v2 have different schemas, billing, and capabilities. | Medium | Target **Google Routes API v2** and **Google Places API (New)** behind internal provider interfaces so API details stay isolated inside `app/integrations/`. |

---

## 2. Proposed Architecture & Project Structure

We preserve the modular monolith structure from Spec Section 6, with minimal justified additions:

- `backend/app/api/v1/locations.py` — Location autocomplete & place-details proxy (required by FR-001 + NFR-002).
- `backend/app/integrations/providers.py` — Abstract interfaces (`RoutesProvider`, `PlacesProvider`) to cleanly switch between `google` and `mock` modes (`MAPS_PROVIDER=mock|google`).
- `backend/app/integrations/mock_providers.py` — Deterministic mock implementations (Bengaluru → Mysuru corridor + nearby restaurants) for credential-free development and testing.
- `backend/app/utils/polyline.py` — Encoded polyline decoding, route segmentation/sampling helpers, and Haversine helper (for sampling interval only — never used as detour distance).
- `backend/alembic/` — Database migrations for PostgreSQL + PostGIS.
- `docker-compose.yml` — Local PostgreSQL + PostGIS database service.

```text
pathbite/
├── docker-compose.yml                 # Local PostgreSQL + PostGIS service
├── README.md                          # Complete setup & run guide
├── specs/
│   ├── PHASE_1_MVP_SPEC.md            # Source of truth
│   └── IMPLEMENTATION_PLAN.md         # This plan
│
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI app, lifespan, CORS, error handlers
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── health.py          # GET /api/v1/health (and /health)
│   │   │       ├── locations.py       # Autocomplete & place details proxy (FR-001)
│   │   │       ├── routes.py          # POST /api/v1/routes (FR-002)
│   │   │       ├── restaurants.py     # Along-route discovery, details, photo proxy (FR-003..007)
│   │   │       └── favorites.py       # Favorites CRUD (FR-009)
│   │   ├── services/
│   │   │   ├── route_service.py       # Route calculation + PostGIS persistence
│   │   │   ├── restaurant_service.py  # Along-route sampling, PostGIS corridor filter, dedup, details
│   │   │   ├── detour_service.py      # Route-based detour calculation + cache
│   │   │   ├── ranking_service.py     # Non-mutating filter & sort logic
│   │   │   └── favorite_service.py    # Anonymous session favorites CRUD
│   │   ├── integrations/
│   │   │   ├── providers.py           # Abstract RoutesProvider & PlacesProvider
│   │   │   ├── google_routes.py       # Google Routes API v2 client
│   │   │   ├── google_places.py       # Google Places API (New) client
│   │   │   └── mock_providers.py      # Deterministic mock data provider
│   │   ├── models/                    # SQLAlchemy ORM models (RouteSearch, Favorite, caches)
│   │   ├── schemas/                   # Pydantic request/response DTOs
│   │   ├── database/                  # Engine, session factory, Base
│   │   ├── core/                      # Settings (pydantic-settings), exceptions, logging
│   │   └── utils/                     # Polyline decode, route sampling, validation helpers
│   ├── alembic/                       # Schema migrations
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── unit/                      # Pure logic tests (corridor math, filter, sort, detour, polyline)
│   │   ├── api/                       # FastAPI TestClient contract & error handling tests
│   │   └── integration/               # Optional PostGIS DB tests
│   ├── .env.example
│   ├── alembic.ini
│   └── requirements.txt
│
├── mobile/
│   ├── src/
│   │   ├── app/ or navigation/        # Screen navigation (Expo Router or React Navigation — see Section 6)
│   │   ├── screens/
│   │   │   ├── HomeScreen.tsx
│   │   │   ├── RouteMapScreen.tsx
│   │   │   ├── RestaurantResultsScreen.tsx
│   │   │   ├── RestaurantDetailsScreen.tsx
│   │   │   └── FavoritesScreen.tsx
│   │   ├── components/                # SearchInput, RestaurantCard, FilterBar, SortSheet, ErrorBanner, EmptyState
│   │   ├── services/                  # Typed API client, session ID helper, navigation deep-link helper
│   │   ├── hooks/                     # useLocation, useRouteSearch, useRestaurants, useFavorites
│   │   ├── types/                     # Shared API TypeScript interfaces
│   │   └── utils/                     # Formatting (distance, duration, price, polyline decode)
│   ├── __tests__/                     # Jest + React Native Testing Library tests
│   ├── assets/
│   ├── app.json
│   ├── package.json
│   └── .env.example
│
└── docs/
    └── API_NOTES.md                   # Updated during implementation/validation
```

---

## 3. API Contracts

All endpoints are prefixed with `/api/v1`. Error responses follow a consistent JSON shape:
```json
{
  "error": {
    "code": "INVALID_COORDINATES",
    "message": "Origin and destination coordinates must be valid latitude/longitude values.",
    "details": null
  }
}
```

### 3.1 Endpoints Defined in Specification

| Method & Path | Req | Purpose | Notes |
|---|---|---|---|
| `POST /api/v1/routes` | FR-002 | Calculate route between origin & destination | Accepts `{ origin: {lat, lng}, destination: {lat, lng}, travel_mode: "DRIVE" }`. Validates lat `[-90,90]`, lng `[-180,180]`, rejects identical origin/destination. Returns `{ route_id, distance_meters, duration_seconds, encoded_polyline, origin, destination }`. |
| `GET /api/v1/restaurants/along-route` | FR-003, FR-004, FR-005, FR-006 | Discover, filter, sort, and paginate restaurants along route | Query params: `route_id` (required), `radius_km` (default `5.0`, max `25.0`), `min_rating` (`0..5`), `price_level` (comma-separated or repeated `1..4`), `cuisine`, `food_preference` (`vegetarian` \| `non_vegetarian` \| `any`), `sort_by` (`rating` \| `detour_time` \| `detour_distance` \| `distance_to_route`), `page` (default `1`), `limit` (default `20`, max `50`). Returns `{ route_id, total, page, limit, data_source, restaurants: [...] }`. |
| `GET /api/v1/restaurants/{place_id}` | FR-007 | Retrieve restaurant details | Returns name, address, lat/lng, rating, review_count, price_level, cuisines, opening_hours, phone_number, photos (proxy URLs), google_maps_uri, dietary_info (`vegetarian`/`non_vegetarian`/`unknown`), attribution. |
| `POST /api/v1/favorites` | FR-009 | Save a restaurant to favorites | Requires `X-Session-Id` header. Body `{ place_id }`. Idempotent / prevents duplicates (returns `201` on create or `200`/`409` — recommend `200` with `already_favorited: true` or `409`; let's confirm). |
| `GET /api/v1/favorites` | FR-009 | List saved restaurants for session | Requires `X-Session-Id` header. Returns saved `place_id`s enriched with cached/fresh restaurant summary. |
| `DELETE /api/v1/favorites/{place_id}` | FR-009 | Remove favorite for session | Requires `X-Session-Id` header. Returns `204 No Content` (or `404` if not found). |

### 3.2 Proposed Supporting Endpoints (Pending Approval)

| Method & Path | Req | Purpose | Rationale |
|---|---|---|---|
| `GET /api/v1/health` | M1 | Liveness + DB connectivity check | Returns `{ status, database, maps_provider }`. |
| `GET /api/v1/locations/autocomplete` | FR-001, NFR-002 | Search place suggestions (`q`, optional `session_token`) | Keeps Google API key strictly on backend. |
| `GET /api/v1/locations/details/{place_id}` | FR-001, NFR-002 | Resolve selected place suggestion to `{ place_id, name, address, latitude, longitude }` | Required after autocomplete selection. |
| `GET /api/v1/restaurants/photos/{photo_id}` | FR-007, NFR-002 | Proxy photo bytes from Google Places Photo API | Prevents leaking API key in mobile image URLs. |

### 3.3 Core Restaurant Item Schema (Along-Route Response)
```json
{
  "place_id": "place_123",
  "name": "Example Restaurant",
  "address": "123 Highway Rd",
  "latitude": 12.5,
  "longitude": 77.1,
  "rating": 4.3,
  "review_count": 250,
  "price_level": 2,
  "cuisines": ["South Indian", "Restaurant"],
  "food_preference": "unknown",
  "distance_to_route_meters": 820,
  "detour_distance_meters": 2500,
  "detour_duration_seconds": 600,
  "detour_status": "available",
  "photo_urls": ["/api/v1/restaurants/photos/mock_photo_1"],
  "attribution": "Mock data"
}
```
Notice `detour_status` (`"available" | "unavailable" | "skipped"`) and `food_preference` (`"vegetarian" | "non_vegetarian" | "unknown"`), ensuring the UI never invents missing values.

---

## 4. Database Schema (PostgreSQL + PostGIS)

1. **`route_searches`** (persisted journey query)
   - `id` (UUID, PK)
   - `origin_latitude`, `origin_longitude` (double precision, NOT NULL)
   - `destination_latitude`, `destination_longitude` (double precision, NOT NULL)
   - `travel_mode` (varchar, default `'DRIVE'`)
   - `distance_meters` (integer, NOT NULL)
   - `duration_seconds` (integer, NOT NULL)
   - `encoded_polyline` (text, NOT NULL)
   - `route_geom` (`geometry(LINESTRING, 4326)`, GiST index) — used for PostGIS `ST_DWithin` & `ST_Distance`
   - `data_source` (varchar, `'google' | 'mock'`)
   - `created_at` (timestamptz)

2. **`restaurant_cache`** (short-lived TTL cache for compliance with Google Maps terms)
   - `id` (UUID, PK)
   - `google_place_id` (varchar, UNIQUE, indexed)
   - `name`, `address`, `phone_number`, `google_maps_uri`
   - `latitude`, `longitude` (double precision)
   - `location_geom` (`geometry(POINT, 4326)`, GiST index)
   - `rating` (numeric(2,1), nullable), `review_count` (integer, nullable), `price_level` (smallint, nullable)
   - `cuisines` (JSONB), `food_preference` (varchar: `'vegetarian' | 'non_vegetarian' | 'unknown'`)
   - `opening_hours` (JSONB, nullable), `photo_refs` (JSONB, nullable)
   - `attribution` (text, nullable)
   - `data_source` (varchar, `'google' | 'mock'`)
   - `fetched_at` (timestamptz), `expires_at` (timestamptz, indexed)

3. **`detour_cache`** (avoids redundant Google Routes API calls)
   - `id` (UUID, PK)
   - `route_id` (UUID, FK → `route_searches.id` ON DELETE CASCADE)
   - `google_place_id` (varchar, indexed)
   - `detour_distance_meters` (integer, nullable)
   - `detour_duration_seconds` (integer, nullable)
   - `status` (varchar: `'available' | 'unavailable'`)
   - `fetched_at` (timestamptz), `expires_at` (timestamptz)
   - UNIQUE(`route_id`, `google_place_id`)

4. **`favorites`** (FR-009)
   - `id` (UUID, PK)
   - `anonymous_session_id` (varchar(128), NOT NULL, indexed)
   - `google_place_id` (varchar, NOT NULL)
   - `created_at` (timestamptz)
   - UNIQUE(`anonymous_session_id`, `google_place_id`)

---

## 5. External Integrations & Mock Mode

- Controlled via backend environment variable `MAPS_PROVIDER=mock|google` (defaults to `mock` in `.env.example` so local dev & CI work immediately without keys).
- **Google Routes API v2** (`google_routes.py`):
  - `POST https://routes.googleapis.com/directions/v2:computeRoutes` with `X-Goog-Api-Key` and minimal `X-Goog-FieldMask` (`routes.distanceMeters,routes.duration,routes.polyline.encodedPolyline`).
  - Supports waypoint `intermediates` for detour calculation (Origin → Restaurant → Destination).
  - Request timeout (e.g., 10s), structured error translation (401/403/429/5xx/timeout → clean API errors).
- **Google Places API (New)** (`google_places.py`):
  - `places:autocomplete`, `places/{id}` (details), `places:searchNearby` (along sampled route circles), and `places/{id}/photos/{ref}/media`.
  - Strict field masks to minimize cost and payload size.
  - Note: Google `searchAlongRoute` can also be evaluated if supported for the project's billing tier; sampled `searchNearby` + PostGIS corridor filter works universally and is easily testable.
- **Mock Provider** (`mock_providers.py`):
  - Clearly marked `data_source: "mock"`.
  - Covers Bengaluru → Mysuru corridor plus fallback generated corridor points for any valid pair of coordinates so UI testing always works cleanly.
  - Includes restaurants with missing rating/price/hours/phone and unknown dietary preference to exercise edge cases.

---

## 6. Requirements Needing Clarification / Confirmation

Please review and confirm these decisions before implementation begins:

1. **Navigation library (Mobile):** Spec allows **Expo Router** or **React Navigation**. I recommend **React Navigation** (bottom tabs for Search/Favorites + native stack for Route Map / Results / Details) — or **Expo Router** if you prefer file-based routing. Which do you prefer?
2. **Favorites duplicate behavior:** When `POST /api/v1/favorites` receives a `place_id` already saved for that session, should it return `200 OK` (idempotent, with `already_favorited: true`) or `409 Conflict`? (Recommend `200 OK` idempotent.)
3. **Detour calculation cap:** To protect API quota and latency, should the backend compute live road detours for the **top 15–20 candidates** (sorted by distance to route first) per request/page, leaving others marked `detour_status: "skipped"` until requested or paginated?
4. **Google Places discovery strategy:** Prefer sampled `searchNearby` along the route polyline (universally supported + PostGIS corridor filter), or Google Places API (New) `searchAlongRoute`? (Recommend `searchNearby` + PostGIS `ST_DWithin` for full control over corridor width & deduplication.)
5. **Dietary filter (`food_preference`):** Confirm that `"unknown"` restaurants should be **excluded** when a user explicitly filters for `"vegetarian"` or `"non_vegetarian"`, and shown with an `"Unknown"` badge when no dietary filter is active (never fabricated).
6. **Git initialization:** Should I initialize a git repository (`git init`) with a root `.gitignore` during Milestone 1?

---

## 7. Milestone Breakdown & Independently Testable Tasks

### Milestone 1 – Project Foundation
*Goal: Both backend and mobile apps bootstrap cleanly, PostgreSQL+PostGIS connects, health check passes.*

| Task ID | Task Description | Spec Ref | Dependencies | Verification / Test |
|---|---|---|---|---|
| M1.1 | Create `docker-compose.yml` for PostgreSQL + PostGIS, root `.gitignore`, and `backend/.env.example`. | NFR-002, Sec 8 | None | Config files valid; compose syntax passes. |
| M1.2 | Initialize FastAPI backend skeleton (`main.py`, `core/config.py`, `core/errors.py`, `database/session.py`, `requirements.txt`). | NFR-004, Sec 6 | M1.1 | `uvicorn app.main:app` starts without errors. |
| M1.3 | Add `GET /api/v1/health` (liveness + DB ping + active `maps_provider`) and Alembic initial setup. | NFR-003, M1 | M1.2 | API test confirms `200` and DB/provider status. |
| M1.4 | Initialize Expo + React Native + TypeScript app in `mobile/` with base theme, API client scaffold, `.env.example`, and navigation shell (5 screen placeholders). | Sec 3.1, Sec 9 | None | `npx tsc --noEmit` passes; Expo config valid. |

### Milestone 2 – Route Management
*Goal: User selects origin/destination (or current GPS), backend calculates route via provider (mock/live), mobile renders route on map.*

| Task ID | Task Description | Spec Ref | Dependencies | Verification / Test |
|---|---|---|---|---|
| M2.1 | Define `RouteSearch` SQLAlchemy model + PostGIS `route_geom` migration + Pydantic schemas. | FR-002, Sec 8 | M1.3 | Migration runs cleanly on PostGIS. |
| M2.2 | Implement `RoutesProvider` & `PlacesProvider` interfaces, `mock_providers.py`, and `google_routes.py` + `google_places.py` (autocomplete & place details). | FR-001, FR-002, Sec 11 | M1.2 | Unit tests with mocked HTTP responses (timeout, 4xx, 5xx, happy path). |
| M2.3 | Implement `GET /api/v1/locations/autocomplete` and `GET /api/v1/locations/details/{place_id}` proxy endpoints. | FR-001, NFR-002 | M2.2 | API contract tests for empty/short query, valid results, provider error. |
| M2.4 | Implement polyline decoder & `route_service.py` + `POST /api/v1/routes` (validates coords, rejects identical points, stores `route_geom`). | FR-002, NFR-003 | M2.1, M2.2 | API tests: valid route, invalid coords, identical coords, API failure. |
| M2.5 | Build Mobile `HomeScreen` (origin/destination search inputs with debounced autocomplete, "Use current location" with graceful permission denial, validation) and `RouteMapScreen` (map, origin/dest markers, route polyline). | FR-001, FR-002, Sec 9 | M1.4, M2.3, M2.4 | Mobile tests for missing inputs, permission denial, route rendering, error state. |

### Milestone 3 – Restaurant Discovery Along Route
*Goal: Discover restaurants across the full route corridor, remove duplicates, filter strictly by corridor width.*

| Task ID | Task Description | Spec Ref | Dependencies | Verification / Test |
|---|---|---|---|---|
| M3.1 | Add `restaurant_cache` SQLAlchemy model + PostGIS `location_geom` migration. | FR-003, Sec 8 | M2.1 | Migration runs cleanly. |
| M3.2 | Implement route segmentation/sampling utility in `utils/polyline.py` (overlapping circles spanning entire route). | FR-003 | M2.4 | Unit tests verify start, mid-route, and end coverage on short & long routes. |
| M3.3 | Extend `google_places.py` and `mock_providers.py` with nearby search along segments; implement `restaurant_service.py` with deduplication by `google_place_id` and PostGIS `ST_DWithin` corridor filtering. | FR-003 | M3.1, M3.2 | Unit/API tests: multi-segment discovery, dedup by `place_id`, outside-corridor exclusion, empty results. |
| M3.4 | Expose `GET /api/v1/restaurants/along-route` (basic un-filtered discovery) and render restaurant markers on Mobile `RouteMapScreen`. | FR-003, Sec 9 | M3.3, M2.5 | API test + mobile map marker rendering test. |

### Milestone 4 – Restaurant Intelligence (Detours, Filtering, Sorting)
*Goal: Calculate actual road detours with caching, support multi-criteria filtering & sorting, present rich results list.*

| Task ID | Task Description | Spec Ref | Dependencies | Verification / Test |
|---|---|---|---|---|
| M4.1 | Add `detour_cache` model + migration. | FR-006, Sec 8 | M3.1 | Migration runs cleanly. |
| M4.2 | Implement `detour_service.py` computing `max(0, alt - base)` distance and duration via `RoutesProvider` with caching, configurable cap, and per-item failure isolation. | FR-006, NFR-001 | M4.1, M2.2 | Unit tests: non-negative clamping, cache hit skips provider, partial failure keeps other restaurants. |
| M4.3 | Implement `ranking_service.py` (pure, non-mutating filtering by rating, price, cuisine, food_preference and sorting by rating, detour_time, detour_distance, distance_to_route with safe null handling). | FR-004, FR-005 | M3.3 | Unit tests: multi-filter, clear filter, unknown dietary handling, missing rating sort, immutability. |
| M4.4 | Wire detour, filter, sort, and pagination params into `GET /api/v1/restaurants/along-route`. | FR-004, FR-005, FR-006 | M4.2, M4.3 | API tests covering query param combinations & validation errors. |
| M4.5 | Build Mobile `RestaurantResultsScreen` + `FilterBar` + `SortControl` + `RestaurantCard` (rating, price, detour distance/time or "Unavailable", dietary badge, loading/empty/error states). | FR-004, FR-005, FR-006, Sec 9 | M4.4, M3.4 | Mobile tests for filter apply/clear, sort change, empty state. |

### Milestone 5 – Restaurant Details, Navigation & Favorites
*Goal: Full restaurant details view (with safe photo proxy), external navigation launch, and persistent anonymous favorites.*

| Task ID | Task Description | Spec Ref | Dependencies | Verification / Test |
|---|---|---|---|---|
| M5.1 | Add `favorites` model + unique constraint migration. | FR-009, Sec 8 | M1.3 | Migration runs cleanly. |
| M5.2 | Implement `GET /api/v1/restaurants/{place_id}` and `GET /api/v1/restaurants/photos/{photo_id}` proxy (no API keys leaked to mobile). | FR-007, NFR-002 | M2.2, M3.1 | API tests: valid details, missing optional fields, not found, key never in response body. |
| M5.3 | Implement `favorite_service.py` and `POST/GET/DELETE /api/v1/favorites` scoped by `X-Session-Id`. | FR-009 | M5.1, M5.2 | API tests: add, duplicate prevention, list, delete, missing session header. |
| M5.4 | Build Mobile `RestaurantDetailsScreen` (gracefully handles missing fields, shows attribution, photo carousel, Favorite toggle, Navigate button opening Google Maps / fallback). | FR-007, FR-008, FR-009 | M5.2, M5.3 | Mobile tests: missing optional fields, navigate deep-link URL & fallback alert, favorite toggle. |
| M5.5 | Build Mobile `FavoritesScreen` (list saved restaurants, navigate to details, remove favorite, empty state). | FR-009, Sec 9 | M5.3, M5.4 | Mobile tests: list display, remove action updates UI. |

### Milestone 6 – Testing, Hardening & Release Validation
*Goal: Complete automated verification, API contract audit, error handling review, and documentation.*

| Task ID | Task Description | Spec Ref | Dependencies | Verification / Test |
|---|---|---|---|---|
| M6.1 | Complete backend test suite audit (all FR/NFR edge cases) and verify 0 paid API calls required during tests. | Sec 10, NFR-003 | M5.x | `pytest` passes cleanly. |
| M6.2 | Complete mobile flow tests, TypeScript check (`tsc --noEmit`), and lint check. | Sec 10, NFR-004 | M5.x | `npm test` and `tsc --noEmit` pass. |
| M6.3 | Write/update `README.md` (local setup, Docker PostGIS, mock vs live env vars, running backend/mobile/tests) and `docs/API_NOTES.md`. | Sec 12 | M6.1, M6.2 | Documentation verified against actual commands and env vars. |
| M6.4 | Run final Definition-of-Done checklist and report completed vs pending/live-credential-dependent items honestly. | Sec 12, Sec 13 | M6.3 | Final validation report delivered. |

---

## 8. Out-of-Scope Reminder (Phase 1 Guardrails)

The following will **NOT** be implemented:
- AI chatbot / LLM recommendations / automatic meal-time predictions
- Live GPS continuous restaurant discovery or background location tracking
- User-submitted reviews, social sharing, group trip planning
- Restaurant booking, food ordering, payments
- Full authentication/login system
- Microservices, Redis, or message brokers
