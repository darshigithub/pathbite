import React from "react";
import { fireEvent, render, waitFor } from "@testing-library/react-native";

import { RestaurantResultsScreen } from "../src/screens/RestaurantResultsScreen";
import * as restaurantApi from "../src/services/restaurantApi";

const mockNavigate = jest.fn();

jest.mock("@react-navigation/native", () => ({
  useNavigation: () => ({ navigate: mockNavigate }),
  useRoute: () => ({ params: { routeId: "route-123" } }),
}));

jest.mock("../src/services/restaurantApi", () => ({
  getRestaurantsAlongRoute: jest.fn(),
  resolvePhotoUrl: (url: string) => url,
}));

describe("RestaurantResultsScreen", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  test("renders restaurants and supports filter clearing", async () => {
    (restaurantApi.getRestaurantsAlongRoute as jest.Mock).mockResolvedValue({
      route_id: "route-123",
      radius_km: 5,
      total: 1,
      page: 1,
      limit: 20,
      data_source: "mock",
      restaurants: [
        {
          place_id: "mock_rest_1",
          name: "Maddur Tiffany's",
          address: "Highway Rd",
          latitude: 12.58,
          longitude: 77.05,
          rating: 4.5,
          review_count: 100,
          price_level: 1,
          cuisines: ["South Indian"],
          food_preference: "vegetarian",
          distance_to_route_meters: 450,
          detour_distance_meters: 1200,
          detour_duration_seconds: 240,
          detour_status: "available",
          photo_urls: [],
          attribution: "Mock data",
        },
      ],
    });

    const { findByText, getByText, getByTestId } = render(<RestaurantResultsScreen />);
    expect(await findByText("Maddur Tiffany's")).toBeTruthy();

    fireEvent.press(getByText("Veg Only"));
    await waitFor(() => {
      expect(restaurantApi.getRestaurantsAlongRoute).toHaveBeenLastCalledWith(
        expect.objectContaining({ foodPreference: "vegetarian" })
      );
    });

    fireEvent.press(getByTestId("clear-filters-btn"));
    await waitFor(() => {
      expect(restaurantApi.getRestaurantsAlongRoute).toHaveBeenLastCalledWith(
        expect.objectContaining({ foodPreference: "any" })
      );
    });
  });

  test("renders empty state when no restaurants match", async () => {
    (restaurantApi.getRestaurantsAlongRoute as jest.Mock).mockResolvedValue({
      route_id: "route-123",
      radius_km: 5,
      total: 0,
      page: 1,
      limit: 20,
      data_source: "mock",
      restaurants: [],
    });

    const { findByText } = render(<RestaurantResultsScreen />);
    expect(await findByText("No restaurants match your criteria")).toBeTruthy();
  });
});
