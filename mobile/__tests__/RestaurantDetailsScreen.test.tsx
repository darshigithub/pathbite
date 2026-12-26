import React from "react";
import { fireEvent, render, waitFor } from "@testing-library/react-native";

import { RestaurantDetailsScreen } from "../src/screens/RestaurantDetailsScreen";
import * as navigationLink from "../src/services/navigationLink";
import * as restaurantApi from "../src/services/restaurantApi";

jest.mock("@react-navigation/native", () => ({
  useRoute: () => ({ params: { placeId: "mock_rest_missing" } }),
}));

jest.mock("../src/services/navigationLink", () => ({
  openNavigation: jest.fn().mockResolvedValue(true),
}));

jest.mock("../src/services/restaurantApi", () => ({
  getRestaurantDetails: jest.fn(),
  listFavorites: jest.fn(),
  addFavorite: jest.fn(),
  removeFavorite: jest.fn(),
  resolvePhotoUrl: (url: string) => url,
}));

describe("RestaurantDetailsScreen", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  test("handles missing optional fields, opens navigation, and toggles favorite", async () => {
    (restaurantApi.getRestaurantDetails as jest.Mock).mockResolvedValue({
      place_id: "mock_rest_missing",
      name: "Roadside Stop",
      address: null,
      latitude: 12.6,
      longitude: 77.1,
      rating: null,
      review_count: null,
      price_level: null,
      cuisines: [],
      food_preference: "unknown",
      phone_number: null,
      opening_hours: null,
      photo_urls: [],
      google_maps_uri: null,
      attribution: "Mock data",
      data_source: "mock",
    });
    (restaurantApi.listFavorites as jest.Mock).mockResolvedValue({ total: 0, favorites: [] });
    (restaurantApi.addFavorite as jest.Mock).mockResolvedValue({
      place_id: "mock_rest_missing",
      already_favorited: false,
      created_at: new Date().toISOString(),
    });

    const { findByText, getByTestId } = render(<RestaurantDetailsScreen />);
    expect(await findByText("Roadside Stop")).toBeTruthy();
    expect(await findByText("Address unavailable")).toBeTruthy();
    expect(await findByText("Unknown")).toBeTruthy();

    fireEvent.press(getByTestId("navigate-btn"));
    await waitFor(() => {
      expect(navigationLink.openNavigation).toHaveBeenCalledWith({
        latitude: 12.6,
        longitude: 77.1,
        label: "Roadside Stop",
      });
    });

    fireEvent.press(getByTestId("favorite-toggle-btn"));
    expect(await findByText("Saved in Favorites")).toBeTruthy();
  });
});
