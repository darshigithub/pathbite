import {
  FavoriteCreateResponse,
  FavoritesListResponse,
  RestaurantDetailsResponse,
  RestaurantsAlongRouteResponse,
  SortOption,
} from "../types/api";
import { apiRequest, getApiBaseUrl } from "./api";
import { getSessionId } from "./session";

export interface AlongRouteQuery {
  routeId: string;
  radiusKm?: number;
  minRating?: number | null;
  priceLevel?: number[] | null;
  cuisine?: string | null;
  foodPreference?: "vegetarian" | "non_vegetarian" | "any" | null;
  sortBy?: SortOption;
  page?: number;
  limit?: number;
}

export function resolvePhotoUrl(relativeOrAbsoluteUrl: string): string {
  if (relativeOrAbsoluteUrl.startsWith("http://") || relativeOrAbsoluteUrl.startsWith("https://")) {
    return relativeOrAbsoluteUrl;
  }
  const base = getApiBaseUrl().replace(/\/api\/v1\/?$/, "");
  return `${base}${relativeOrAbsoluteUrl}`;
}

export async function getRestaurantsAlongRoute(
  query: AlongRouteQuery
): Promise<RestaurantsAlongRouteResponse> {
  const params = new URLSearchParams({
    route_id: query.routeId,
    radius_km: String(query.radiusKm ?? 5.0),
    sort_by: query.sortBy ?? "distance_to_route",
    page: String(query.page ?? 1),
    limit: String(query.limit ?? 20),
  });

  if (query.minRating !== null && query.minRating !== undefined) {
    params.set("min_rating", String(query.minRating));
  }
  if (query.priceLevel && query.priceLevel.length > 0) {
    for (const p of query.priceLevel) {
      params.append("price_level", String(p));
    }
  }
  if (query.cuisine && query.cuisine.trim()) {
    params.set("cuisine", query.cuisine.trim());
  }
  if (query.foodPreference && query.foodPreference !== "any") {
    params.set("food_preference", query.foodPreference);
  }

  return apiRequest<RestaurantsAlongRouteResponse>(
    `/restaurants/along-route?${params.toString()}`
  );
}

export async function getRestaurantDetails(placeId: string): Promise<RestaurantDetailsResponse> {
  return apiRequest<RestaurantDetailsResponse>(`/restaurants/${encodeURIComponent(placeId)}`);
}

export async function addFavorite(placeId: string): Promise<FavoriteCreateResponse> {
  const sessionId = await getSessionId();
  return apiRequest<FavoriteCreateResponse>("/favorites", {
    method: "POST",
    headers: { "X-Session-Id": sessionId },
    body: JSON.stringify({ place_id: placeId }),
  });
}

export async function listFavorites(): Promise<FavoritesListResponse> {
  const sessionId = await getSessionId();
  return apiRequest<FavoritesListResponse>("/favorites", {
    headers: { "X-Session-Id": sessionId },
  });
}

export async function removeFavorite(placeId: string): Promise<void> {
  const sessionId = await getSessionId();
  return apiRequest<void>(`/favorites/${encodeURIComponent(placeId)}`, {
    method: "DELETE",
    headers: { "X-Session-Id": sessionId },
  });
}
