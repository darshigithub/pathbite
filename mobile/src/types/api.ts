export interface Coordinates {
  latitude: number;
  longitude: number;
}

export interface ApiErrorPayload {
  error: {
    code: string;
    message: string;
    details?: unknown;
  };
}

export interface HealthStatus {
  status: "ok" | "degraded";
  database: "connected" | "unavailable";
  maps_provider: "mock" | "google";
}

export interface LocationSuggestion {
  place_id: string;
  main_text: string;
  secondary_text: string | null;
  description: string;
}

export interface LocationAutocompleteResponse {
  suggestions: LocationSuggestion[];
  data_source: string;
}

export interface LocationDetailsResponse {
  place_id: string;
  name: string;
  address: string | null;
  latitude: number;
  longitude: number;
  data_source: string;
}

export interface RouteRequest {
  origin: Coordinates;
  destination: Coordinates;
  travel_mode?: "DRIVE";
}

export interface RouteResponse {
  route_id: string;
  origin: Coordinates;
  destination: Coordinates;
  travel_mode: "DRIVE";
  distance_meters: number;
  duration_seconds: number;
  encoded_polyline: string;
  data_source: string;
}

export type FoodPreference = "vegetarian" | "non_vegetarian" | "unknown";
export type DetourStatus = "available" | "unavailable" | "skipped";
export type SortOption = "rating" | "detour_time" | "detour_distance" | "distance_to_route";

export interface RestaurantSummary {
  place_id: string;
  name: string;
  address: string | null;
  latitude: number;
  longitude: number;
  rating: number | null;
  review_count: number | null;
  price_level: number | null;
  cuisines: string[];
  food_preference: FoodPreference;
  distance_to_route_meters: number;
  detour_distance_meters: number | null;
  detour_duration_seconds: number | null;
  detour_status: DetourStatus;
  photo_urls: string[];
  attribution: string | null;
}

export interface RestaurantsAlongRouteResponse {
  route_id: string;
  radius_km: number;
  total: number;
  page: number;
  limit: number;
  data_source: string;
  restaurants: RestaurantSummary[];
}

export interface RestaurantDetailsResponse {
  place_id: string;
  name: string;
  address: string | null;
  latitude: number;
  longitude: number;
  rating: number | null;
  review_count: number | null;
  price_level: number | null;
  cuisines: string[];
  food_preference: FoodPreference;
  phone_number: string | null;
  opening_hours: string[] | null;
  photo_urls: string[];
  google_maps_uri: string | null;
  attribution: string | null;
  data_source: string;
}

export interface FavoriteCreateResponse {
  place_id: string;
  already_favorited: boolean;
  created_at: string;
}

export interface FavoriteItem {
  place_id: string;
  created_at: string;
  restaurant: RestaurantDetailsResponse | null;
}

export interface FavoritesListResponse {
  total: number;
  favorites: FavoriteItem[];
}

