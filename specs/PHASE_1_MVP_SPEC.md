# RouteBite AI – Phase 1 MVP Specification

**Document:** Product & Technical Specification  
**Version:** 1.0  
**Development Approach:** Spec-Driven Development  
**Phase:** Phase 1 – Core MVP

---

# 1. Project Overview

## 1.1 Product Description

RouteBite AI is a mobile application that helps travelers discover restaurants located along their travel route.

Users provide their starting location and destination. The application calculates the route and discovers nearby restaurants that require minimal additional travel time.

Users can explore restaurants, apply filters, view restaurant details, compare detour distances and navigate to their selected restaurant.

## 1.2 Problem Statement

Travelers frequently struggle to find suitable restaurants while traveling between two locations.

Existing restaurant discovery applications generally focus on finding restaurants around the user's current location rather than identifying restaurants that are convenient along a planned journey.

RouteBite aims to solve this problem through route-based restaurant discovery.

## 1.3 Phase 1 Objective

Build a functional mobile MVP that supports:

1. Origin and destination selection.
2. Route calculation.
3. Restaurant discovery along the calculated route.
4. Restaurant filtering and sorting.
5. Restaurant details.
6. Detour distance and estimated detour time.
7. Navigation to a selected restaurant.
8. Favorite restaurant management.

---

# 2. Scope Definition

## 2.1 In Scope

| Feature | Description |
|---|---|
| Location Search | Search and select origin and destination |
| Route Calculation | Calculate travel route |
| Map Display | Display route on an interactive map |
| Restaurant Discovery | Find restaurants along the route |
| Restaurant Filtering | Filter by rating, price, cuisine and food preferences |
| Restaurant Sorting | Sort by rating, distance and detour time |
| Restaurant Details | Display available restaurant information |
| Detour Calculation | Calculate additional travel distance and time |
| Navigation | Open selected restaurant in navigation |
| Favorites | Save and retrieve favorite restaurants |

## 2.2 Out of Scope

The following features must NOT be implemented in Phase 1:

- AI chatbot.
- AI-based food recommendations.
- Automatic meal-time predictions.
- Live GPS-based restaurant discovery.
- Continuous background location tracking.
- User-submitted reviews.
- Social sharing.
- Group trip planning.
- Restaurant booking.
- Food ordering and payment.
- Microservices architecture.
- Complex agentic workflows.

Do not implement these features unless explicitly requested in a future specification.

---

# 3. Technology Stack

Use the following technology stack.

## 3.1 Mobile Application

- React Native.
- Expo.
- TypeScript.
- React Navigation or Expo Router.
- Google Maps integration using a compatible React Native maps solution.

## 3.2 Backend

- Python.
- FastAPI.
- Pydantic.
- SQLAlchemy.
- REST APIs.

## 3.3 Database

- PostgreSQL.
- PostGIS for geographical queries.

## 3.4 External Integrations

- Google Maps Platform.
- Google Places API for restaurant discovery.
- Google Routes API for route calculation and travel duration.

## 3.5 Architecture

Use a modular monolithic architecture.

The backend must be a single FastAPI application with clearly separated modules.

Do not introduce microservices, message brokers, Redis or unnecessary infrastructure.

---

# 4. Functional Requirements

## FR-001: Origin and Destination Search

The application must allow users to search for:

- Starting location.
- Destination location.

Requirements:

1. Provide location autocomplete.
2. Allow users to select a location from search suggestions.
3. Allow the user to use their current location as the origin, with permission.
4. Validate that both origin and destination are selected.
5. Display a useful error message for invalid locations.

Acceptance Criteria:

- User can search and select an origin.
- User can search and select a destination.
- Application must not calculate a route when required locations are missing.
- Location permission denial must not crash the application.

## FR-002: Route Calculation

The backend must calculate a route between the selected origin and destination.

Requirements:

1. Accept origin and destination coordinates.
2. Integrate with Google Routes API.
3. Retrieve route geometry, distance and estimated duration.
4. Support driving mode initially.
5. Return route information to the mobile application.
6. Handle invalid requests and external API failures.

Acceptance Criteria:

- A valid request returns route geometry.
- Route distance and estimated duration are displayed.
- Invalid coordinates return a meaningful error.
- External API failures are handled gracefully.

## FR-003: Restaurant Discovery Along Route

This is the primary feature of RouteBite.

The backend must discover restaurants near the calculated route rather than searching only around the origin.

Requirements:

1. Receive the calculated route geometry.
2. Identify relevant geographical search areas along the route.
3. Search restaurants using Google Places API.
4. Consider restaurants within a configurable route corridor.
5. Avoid returning duplicate restaurants.
6. Exclude restaurants outside the configured search radius.
7. Return restaurant information with geographical coordinates.
8. Support pagination or result limits where appropriate.

Initial default configuration:

- Route corridor width: 5 km on either side of the route.
- Maximum results: 50 restaurants.
- Search category: Restaurants.
- Search results must be configurable.

Important:

Do not simply search around the origin and destination.

The system must identify restaurants along the complete route.

Acceptance Criteria:

- Restaurants are discovered from multiple route segments.
- Duplicate restaurants are removed using Google Place ID.
- Restaurants outside the configured corridor are excluded.
- Empty results are handled properly.
- External API limitations and missing data are handled gracefully.

## FR-004: Restaurant Filtering

Provide the following filters:

1. Minimum rating.
2. Price category.
3. Cuisine or restaurant type, where supported.
4. Vegetarian preference, where reliable data is available.
5. Non-vegetarian preference, where reliable data is available.

Important:

Do not assume Google Places provides reliable vegetarian/non-vegetarian classification for every restaurant.

Where the information is unavailable, show it as unknown rather than inventing or guessing.

Acceptance Criteria:

- Users can apply multiple filters.
- Results update based on selected filters.
- Clearing filters restores the original results.
- Missing restaurant information does not cause errors.

## FR-005: Restaurant Sorting

Provide sorting options:

- Highest rating.
- Lowest detour time.
- Shortest detour distance.
- Nearest to route.

Acceptance Criteria:

- Sorting produces correctly ordered results.
- Missing rating information is handled safely.
- Sorting must not modify the original restaurant data.

## FR-006: Detour Calculation

For every restaurant, calculate the additional travel distance and estimated travel time required to visit it.

Calculation:

Detour Distance = Distance(Origin → Restaurant → Destination) - Distance(Origin → Destination)

Detour Time = Duration(Origin → Restaurant → Destination) - Duration(Origin → Destination)

Requirements:

1. Use route calculation APIs for the alternative journey.
2. Compare the alternative journey with the original journey.
3. Display additional distance and time.
4. Avoid treating straight-line distance as actual driving distance.
5. Cache results where appropriate to avoid unnecessary API requests.

Important:

Detour must be calculated using actual route alternatives, not only geographical distance.

Acceptance Criteria:

- Every restaurant has detour information when successfully calculated.
- Detour distance and time are non-negative.
- Failed detour calculations must not prevent other restaurants from displaying.
- Clearly distinguish unavailable detour information.

## FR-007: Restaurant Details

Display the following information when available:

- Restaurant name.
- Address.
- Rating.
- Number of reviews.
- Price level.
- Cuisine or category.
- Opening hours.
- Contact number.
- Restaurant photos.
- Google Maps location.

Acceptance Criteria:

- Selecting a restaurant opens its details screen.
- Missing optional fields do not break the screen.
- Display only information available from authorized API responses.

## FR-008: Navigation

Allow users to navigate to a selected restaurant.

Requirements:

1. Provide a Navigate button.
2. Open Google Maps or a compatible navigation application.
3. Set the selected restaurant as the destination.
4. Allow the user to continue their journey to the original destination afterward.

Acceptance Criteria:

- Selecting Navigate opens the appropriate navigation application.
- Restaurant coordinates are passed correctly.
- Handle devices without the requested navigation application.

## FR-009: Favorites

Allow users to save restaurants.

Requirements:

1. Save a restaurant to favorites.
2. Remove a restaurant from favorites.
3. Retrieve saved restaurants.
4. Avoid duplicate favorite entries.

For Phase 1, implement simple anonymous/local or lightweight user-based favorites. Do not build a complete authentication system unless necessary.

Acceptance Criteria:

- A saved restaurant appears in favorites.
- Removing a favorite updates the list.
- Duplicate entries are prevented.

---

# 5. Non-Functional Requirements

## NFR-001: Performance

- Avoid unnecessary external API calls.
- Use pagination or result limits.
- Use caching where appropriate.
- Avoid blocking the mobile UI during API requests.
- Show loading indicators during searches.

## NFR-002: Security

- Never expose Google API secrets in the mobile application.
- Keep backend secrets in environment variables.
- Provide an `.env.example` file.
- Validate incoming API requests.
- Do not commit real API keys.

## NFR-003: Error Handling

Handle:

- Network failures.
- Invalid coordinates.
- Google API errors.
- No restaurants found.
- Missing restaurant information.
- Database failures.
- Location permission denial.

Return meaningful error messages.

## NFR-004: Maintainability

- Use modular architecture.
- Follow Python and TypeScript conventions.
- Use type annotations.
- Avoid unnecessary abstractions.
- Write reusable services.
- Add automated tests.

---

# 6. Backend Architecture

Use the following proposed structure:

```text
routebite-ai/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   │
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── routes.py
│   │   │       ├── restaurants.py
│   │   │       └── favorites.py
│   │   │
│   │   ├── services/
│   │   │   ├── route_service.py
│   │   │   ├── restaurant_service.py
│   │   │   ├── detour_service.py
│   │   │   └── ranking_service.py
│   │   │
│   │   ├── integrations/
│   │   │   ├── google_routes.py
│   │   │   └── google_places.py
│   │   │
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── database/
│   │   ├── core/
│   │   └── utils/
│   │
│   ├── tests/
│   ├── .env.example
│   └── requirements.txt
│
├── mobile/
│   ├── src/
│   │   ├── screens/
│   │   ├── components/
│   │   ├── navigation/
│   │   ├── services/
│   │   ├── hooks/
│   │   ├── types/
│   │   └── utils/
│   │
│   ├── assets/
│   └── app.json
│
├── specs/
│   └── PHASE_1_MVP_SPEC.md
│
├── docs/
│
└── README.md
```

The AI agent may adjust the structure when technically justified, but must preserve the modular architecture and explain significant deviations.

---

# 7. API Contract

Implement the following initial endpoints.

## POST /api/v1/routes

Request:

```json
{
  "origin": {
    "latitude": 12.9716,
    "longitude": 77.5946
  },
  "destination": {
    "latitude": 12.2958,
    "longitude": 76.6394
  },
  "travel_mode": "DRIVE"
}
```

Response:

```json
{
  "route_id": "route_123",
  "distance_meters": 145000,
  "duration_seconds": 10800,
  "encoded_polyline": "encoded_route_geometry"
}
```

## GET /api/v1/restaurants/along-route

Query parameters:

- route_id
- radius_km
- min_rating
- price_level
- cuisine
- food_preference
- sort_by
- page
- limit

Response:

```json
{
  "total": 2,
  "restaurants": [
    {
      "place_id": "place_123",
      "name": "Example Restaurant",
      "latitude": 12.5,
      "longitude": 77.1,
      "rating": 4.3,
      "review_count": 250,
      "price_level": 2,
      "detour_distance_meters": 2500,
      "detour_duration_seconds": 600
    }
  ]
}
```

## GET /api/v1/restaurants/{place_id}

Retrieve restaurant details.

## POST /api/v1/favorites

Save a restaurant.

## GET /api/v1/favorites

Retrieve saved restaurants.

## DELETE /api/v1/favorites/{place_id}

Remove a restaurant from favorites.

The examples above are illustrative API contracts. Adjust optional fields based on actual provider capabilities and implementation decisions.

---

# 8. Database Design

Use PostgreSQL with PostGIS.

Initial entities:

## Restaurant

- id
- google_place_id
- name
- address
- latitude
- longitude
- rating
- review_count
- price_level
- cuisine
- phone_number
- opening_hours
- created_at
- updated_at

## Favorite

- id
- user_id or anonymous_session_id
- google_place_id
- created_at

## RouteSearch

- id
- origin_latitude
- origin_longitude
- destination_latitude
- destination_longitude
- distance_meters
- duration_seconds
- encoded_polyline
- created_at

Do not store unnecessary copies of Google Places content. Review applicable Google Maps Platform storage, attribution, caching and display requirements before deciding which provider fields can be persisted and for how long.

---

# 9. Mobile Application Screens

Implement these screens:

## Screen 1: Home

- Origin input.
- Destination input.
- Current location option.
- Search route button.

## Screen 2: Route Map

- Interactive map.
- Origin marker.
- Destination marker.
- Calculated route.
- Restaurant markers.
- Restaurant discovery results.

## Screen 3: Restaurant Results

- Restaurant cards.
- Rating.
- Price category.
- Detour distance.
- Detour time.
- Filter and sorting options.

## Screen 4: Restaurant Details

- Restaurant information.
- Available photos.
- Address.
- Rating and reviews.
- Opening hours.
- Navigate button.
- Favorite button.

## Screen 5: Favorites

- List of saved restaurants.
- Restaurant details navigation.
- Remove favorite action.

The mobile UI should be simple, modern and responsive.

---

# 10. Testing Requirements

Use automated tests.

## Backend Tests

- Route API validation.
- Invalid location handling.
- Restaurant discovery.
- Duplicate restaurant removal.
- Route corridor filtering.
- Restaurant filtering.
- Restaurant sorting.
- Detour calculations.
- External API failure handling.
- Favorites CRUD operations.

## Mobile Tests

- Origin and destination selection.
- Route search.
- Map rendering.
- Restaurant results.
- Filter interactions.
- Restaurant details.
- Navigation action.
- Favorites interactions.
- Loading and error states.

Use mocked external API responses for automated tests. Do not require paid Google API calls in every test execution.

---

# 11. External API Integration Rules

1. Use Google Routes API for route calculations.
2. Use Google Places API for restaurant discovery.
3. Keep API keys and secrets on the backend where possible.
4. Use environment variables.
5. Implement request timeouts.
6. Implement sensible error handling.
7. Avoid unnecessary repeated API calls.
8. Respect Google Maps Platform terms, attribution and data storage restrictions.
9. Do not scrape Google Maps.
10. Do not invent restaurant information when the API does not provide it.

Provide a mock integration mode so the application can be developed and tested without active Google API credentials.

---

# 12. Definition of Done

Phase 1 is complete only when:

- The mobile application starts successfully.
- The FastAPI backend starts successfully.
- Database connection works.
- User can select origin and destination.
- A real route can be calculated using the configured provider.
- Restaurants can be discovered along the route.
- Duplicate restaurants are removed.
- Filters and sorting work.
- Detour distance and duration are calculated where supported.
- Restaurant details are displayed.
- Navigation works.
- Favorites work.
- Backend automated tests pass.
- Important mobile flows are tested.
- Environment configuration is documented.
- README contains complete local setup instructions.

---

# 13. Implementation Constraints

The AI development agent must follow these rules:

1. Read this entire specification before implementation.
2. Do not immediately generate the entire application.
3. First inspect the workspace and identify existing code.
4. Create an implementation plan.
5. Identify missing requirements and technical risks.
6. Do not invent external API capabilities.
7. Do not hardcode API keys.
8. Do not introduce unnecessary dependencies.
9. Do not implement Phase 2 features.
10. Do not silently change API contracts.
11. Keep implementation aligned with this specification.
12. Update documentation when implementation decisions change.
13. Run relevant tests after each implementation milestone.
14. Report completed, incomplete and unsupported requirements honestly.

---

# 14. Development Milestones

Implement in the following order:

**Milestone 1 – Project Foundation**
- Initialize mobile application.
- Initialize FastAPI backend.
- Configure PostgreSQL/PostGIS.
- Add environment configuration.
- Establish health-check endpoint.

**Milestone 2 – Route Management**
- Implement location selection.
- Integrate Google Routes API.
- Implement route calculation API.
- Display route on mobile map.

**Milestone 3 – Restaurant Discovery**
- Integrate Google Places API.
- Search restaurants along the route.
- Implement route corridor filtering.
- Remove duplicate results.

**Milestone 4 – Restaurant Intelligence**
- Implement detour calculation.
- Implement filters.
- Implement sorting.
- Display restaurant results.

**Milestone 5 – Restaurant Details and Favorites**
- Implement details screen.
- Implement navigation.
- Implement favorites.

**Milestone 6 – Testing and Release**
- Backend tests.
- Mobile flow tests.
- Error handling.
- Performance checks.
- Documentation.
- MVP validation.

---

# Final Product Goal

Deliver a working RouteBite AI mobile MVP where a traveler can enter an origin and destination, discover restaurants along the journey, compare ratings and detour times, select a restaurant and navigate to it.

The primary success metric is:

**Can a traveler discover a suitable restaurant along their journey without manually searching for restaurants outside the travel route?**