import React from "react";
import { fireEvent, render, waitFor } from "@testing-library/react-native";

import { FavoritesScreen } from "../src/screens/FavoritesScreen";
import * as restaurantApi from "../src/services/restaurantApi";

const mockNavigate = jest.fn();

jest.mock("@react-navigation/native", () => ({
  useNavigation: () => ({ navigate: mockNavigate }),
  useFocusEffect: (cb: () => void) => {
    const ReactLib = require("react");
    ReactLib.useEffect(() => {
      cb();
    }, [cb]);
  },
}));

jest.mock("../src/services/restaurantApi", () => ({
  listFavorites: jest.fn(),
  removeFavorite: jest.fn(),
}));

describe("FavoritesScreen", () => {
  test("lists favorites and removes one on press", async () => {
    (restaurantApi.listFavorites as jest.Mock).mockResolvedValue({
      total: 1,
      favorites: [
        {
          place_id: "fav_1",
          created_at: new Date().toISOString(),
          restaurant: {
            place_id: "fav_1",
            name: "Highway Cafe",
            address: "NH 275",
            latitude: 12.5,
            longitude: 77.0,
            rating: 4.4,
            review_count: 50,
            price_level: 2,
            cuisines: ["Cafe"],
            food_preference: "unknown",
            phone_number: null,
            opening_hours: null,
            photo_urls: [],
            google_maps_uri: null,
            attribution: null,
            data_source: "mock",
          },
        },
      ],
    });
    (restaurantApi.removeFavorite as jest.Mock).mockResolvedValue(undefined);

    const { findByText, getByTestId } = render(<FavoritesScreen />);
    expect(await findByText("Highway Cafe")).toBeTruthy();

    fireEvent.press(getByTestId("remove-favorite-fav_1"));
    await waitFor(() => {
      expect(restaurantApi.removeFavorite).toHaveBeenCalledWith("fav_1");
    });
    expect(await findByText("No saved restaurants yet")).toBeTruthy();
  });
});
