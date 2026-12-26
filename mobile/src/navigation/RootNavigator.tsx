import React from "react";
import { createBottomTabNavigator } from "@react-navigation/bottom-tabs";
import { NavigationContainer } from "@react-navigation/native";
import { createNativeStackNavigator } from "@react-navigation/native-stack";

import { FavoritesScreen } from "../screens/FavoritesScreen";
import { HomeScreen } from "../screens/HomeScreen";
import { RestaurantDetailsScreen } from "../screens/RestaurantDetailsScreen";
import { RestaurantResultsScreen } from "../screens/RestaurantResultsScreen";
import { RouteMapScreen } from "../screens/RouteMapScreen";
import { colors } from "../theme";

export type RootTabParamList = {
  HomeTab: undefined;
  FavoritesTab: undefined;
};

export type RootStackParamList = {
  MainTabs: undefined;
  RouteMap: { routeId: string };
  RestaurantResults: { routeId: string };
  RestaurantDetails: { placeId: string; routeId?: string };
};

const Tab = createBottomTabNavigator<RootTabParamList>();
const Stack = createNativeStackNavigator<RootStackParamList>();

function MainTabs() {
  return (
    <Tab.Navigator
      screenOptions={{
        tabBarActiveTintColor: colors.primary,
        tabBarInactiveTintColor: colors.textSecondary,
        headerShown: false,
      }}
    >
      <Tab.Screen name="HomeTab" component={HomeScreen} options={{ title: "Search" }} />
      <Tab.Screen name="FavoritesTab" component={FavoritesScreen} options={{ title: "Favorites" }} />
    </Tab.Navigator>
  );
}

export function RootNavigator() {
  return (
    <NavigationContainer>
      <Stack.Navigator
        screenOptions={{
          headerTintColor: colors.primary,
          headerTitleStyle: { color: colors.text },
          headerStyle: { backgroundColor: colors.surface },
        }}
      >
        <Stack.Screen name="MainTabs" component={MainTabs} options={{ headerShown: false }} />
        <Stack.Screen name="RouteMap" component={RouteMapScreen} options={{ title: "Route Map" }} />
        <Stack.Screen
          name="RestaurantResults"
          component={RestaurantResultsScreen}
          options={{ title: "Along Your Route" }}
        />
        <Stack.Screen
          name="RestaurantDetails"
          component={RestaurantDetailsScreen}
          options={{ title: "Restaurant Details" }}
        />
      </Stack.Navigator>
    </NavigationContainer>
  );
}
