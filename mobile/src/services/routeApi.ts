import {
  LocationAutocompleteResponse,
  LocationDetailsResponse,
  RouteRequest,
  RouteResponse,
} from "../types/api";
import { apiRequest } from "./api";

export async function autocompleteLocations(
  query: string,
  sessionToken?: string
): Promise<LocationAutocompleteResponse> {
  const params = new URLSearchParams({ q: query });
  if (sessionToken) params.set("session_token", sessionToken);
  return apiRequest<LocationAutocompleteResponse>(`/locations/autocomplete?${params.toString()}`);
}

export async function getLocationDetails(
  placeId: string,
  sessionToken?: string
): Promise<LocationDetailsResponse> {
  const params = new URLSearchParams();
  if (sessionToken) params.set("session_token", sessionToken);
  const qs = params.toString() ? `?${params.toString()}` : "";
  return apiRequest<LocationDetailsResponse>(`/locations/details/${encodeURIComponent(placeId)}${qs}`);
}

export async function calculateRoute(payload: RouteRequest): Promise<RouteResponse> {
  return apiRequest<RouteResponse>("/routes", {
    method: "POST",
    body: JSON.stringify({
      ...payload,
      travel_mode: payload.travel_mode ?? "DRIVE",
    }),
  });
}

export async function getRoute(routeId: string): Promise<RouteResponse> {
  return apiRequest<RouteResponse>(`/routes/${encodeURIComponent(routeId)}`);
}
