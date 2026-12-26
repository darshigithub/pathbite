import React from "react";
import { fireEvent, render, waitFor } from "@testing-library/react-native";
import * as Location from "expo-location";

import { HomeScreen } from "../src/screens/HomeScreen";

const mockNavigate = jest.fn();

jest.mock("@react-navigation/native", () => ({
  useNavigation: () => ({ navigate: mockNavigate }),
}));

jest.mock("expo-location", () => ({
  requestForegroundPermissionsAsync: jest.fn(),
  getCurrentPositionAsync: jest.fn(),
  Accuracy: { Balanced: 3 },
}));

describe("HomeScreen", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  test("shows validation error when searching without selected locations", () => {
    const { getByTestId, getByText } = render(<HomeScreen />);
    fireEvent.press(getByTestId("search-route-btn"));
    expect(
      getByText("Please select both a starting location and a destination from suggestions.")
    ).toBeTruthy();
    expect(mockNavigate).not.toHaveBeenCalled();
  });

  test("handles denied location permission gracefully", async () => {
    (Location.requestForegroundPermissionsAsync as jest.Mock).mockResolvedValue({
      status: "denied",
    });
    const { getByTestId, findByText } = render(<HomeScreen />);
    fireEvent.press(getByTestId("use-current-location-btn"));

    await waitFor(async () => {
      expect(
        await findByText(
          "Location permission was denied. Please search for your starting location manually."
        )
      ).toBeTruthy();
    });
  });
});
