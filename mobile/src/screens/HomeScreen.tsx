import React, { useEffect, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import * as Location from "expo-location";
import { useNavigation } from "@react-navigation/native";
import { NativeStackNavigationProp } from "@react-navigation/native-stack";

import { RootStackParamList } from "../navigation/RootNavigator";
import {
  autocompleteLocations,
  calculateRoute,
  getLocationDetails,
} from "../services/routeApi";
import { colors, radius, spacing } from "../theme";
import { Coordinates, LocationSuggestion } from "../types/api";

interface SelectedLocation {
  label: string;
  coordinates: Coordinates;
}

type NavProp = NativeStackNavigationProp<RootStackParamList>;

export function HomeScreen() {
  const navigation = useNavigation<NavProp>();

  const [originQuery, setOriginQuery] = useState("");
  const [destinationQuery, setDestinationQuery] = useState("");
  const [origin, setOrigin] = useState<SelectedLocation | null>(null);
  const [destination, setDestination] = useState<SelectedLocation | null>(null);

  const [originSuggestions, setOriginSuggestions] = useState<LocationSuggestion[]>([]);
  const [destinationSuggestions, setDestinationSuggestions] = useState<LocationSuggestion[]>([]);
  const [activeField, setActiveField] = useState<"origin" | "destination" | null>(null);

  const [locating, setLocating] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    if (activeField !== "origin" || originQuery.trim().length < 2) {
      setOriginSuggestions([]);
      return;
    }
    const timer = setTimeout(async () => {
      try {
        const res = await autocompleteLocations(originQuery.trim());
        setOriginSuggestions(res.suggestions);
      } catch (err) {
        setOriginSuggestions([]);
        setErrorMessage(err instanceof Error ? err.message : "Failed to search locations.");
      }
    }, 300);
    return () => clearTimeout(timer);
  }, [originQuery, activeField]);

  useEffect(() => {
    if (activeField !== "destination" || destinationQuery.trim().length < 2) {
      setDestinationSuggestions([]);
      return;
    }
    const timer = setTimeout(async () => {
      try {
        const res = await autocompleteLocations(destinationQuery.trim());
        setDestinationSuggestions(res.suggestions);
      } catch (err) {
        setDestinationSuggestions([]);
        setErrorMessage(err instanceof Error ? err.message : "Failed to search locations.");
      }
    }, 300);
    return () => clearTimeout(timer);
  }, [destinationQuery, activeField]);

  async function handleSelectSuggestion(field: "origin" | "destination", suggestion: LocationSuggestion) {
    setErrorMessage(null);
    try {
      const details = await getLocationDetails(suggestion.place_id);
      const selected: SelectedLocation = {
        label: details.name || suggestion.main_text,
        coordinates: { latitude: details.latitude, longitude: details.longitude },
      };
      if (field === "origin") {
        setOrigin(selected);
        setOriginQuery(selected.label);
        setOriginSuggestions([]);
      } else {
        setDestination(selected);
        setDestinationQuery(selected.label);
        setDestinationSuggestions([]);
      }
      setActiveField(null);
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : "Could not load selected location.");
    }
  }

  async function handleUseCurrentLocation() {
    setErrorMessage(null);
    setLocating(true);
    try {
      const permission = await Location.requestForegroundPermissionsAsync();
      if (permission.status !== "granted") {
        setErrorMessage(
          "Location permission was denied. Please search for your starting location manually."
        );
        return;
      }
      const current = await Location.getCurrentPositionAsync({
        accuracy: Location.Accuracy.Balanced,
      });
      setOrigin({
        label: "Current Location",
        coordinates: {
          latitude: current.coords.latitude,
          longitude: current.coords.longitude,
        },
      });
      setOriginQuery("Current Location");
      setOriginSuggestions([]);
      setActiveField(null);
    } catch {
      setErrorMessage("Unable to fetch your current location. Please enter it manually.");
    } finally {
      setLocating(false);
    }
  }

  async function handleSearchRoute() {
    if (!origin || !destination) {
      setErrorMessage("Please select both a starting location and a destination from suggestions.");
      return;
    }

    setErrorMessage(null);
    setSubmitting(true);
    try {
      const route = await calculateRoute({
        origin: origin.coordinates,
        destination: destination.coordinates,
        travel_mode: "DRIVE",
      });
      navigation.navigate("RouteMap", { routeId: route.route_id });
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to calculate route.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={styles.content}
      keyboardShouldPersistTaps="handled"
    >
      <Text style={styles.brand}>RouteBite AI</Text>
      <Text style={styles.tagline}>Discover great restaurants right along your journey.</Text>

      <View style={styles.card}>
        <Text style={styles.label}>Origin</Text>
        <TextInput
          testID="origin-input"
          style={styles.input}
          placeholder="Search starting location"
          placeholderTextColor={colors.textSecondary}
          value={originQuery}
          onFocus={() => setActiveField("origin")}
          onChangeText={(text) => {
            setOriginQuery(text);
            setOrigin(null);
            setActiveField("origin");
          }}
        />
        <Pressable
          testID="use-current-location-btn"
          style={styles.locationBtn}
          onPress={handleUseCurrentLocation}
          disabled={locating}
        >
          <Text style={styles.locationBtnText}>
            {locating ? "Getting current location..." : "Use current location"}
          </Text>
        </Pressable>

        {activeField === "origin" && originSuggestions.length > 0 && (
          <View style={styles.suggestionsBox}>
            {originSuggestions.map((item) => (
              <Pressable
                key={item.place_id}
                style={styles.suggestionRow}
                onPress={() => handleSelectSuggestion("origin", item)}
              >
                <Text style={styles.suggestionMain}>{item.main_text}</Text>
                {item.secondary_text ? (
                  <Text style={styles.suggestionSub}>{item.secondary_text}</Text>
                ) : null}
              </Pressable>
            ))}
          </View>
        )}

        <Text style={[styles.label, { marginTop: spacing.md }]}>Destination</Text>
        <TextInput
          testID="destination-input"
          style={styles.input}
          placeholder="Search destination"
          placeholderTextColor={colors.textSecondary}
          value={destinationQuery}
          onFocus={() => setActiveField("destination")}
          onChangeText={(text) => {
            setDestinationQuery(text);
            setDestination(null);
            setActiveField("destination");
          }}
        />

        {activeField === "destination" && destinationSuggestions.length > 0 && (
          <View style={styles.suggestionsBox}>
            {destinationSuggestions.map((item) => (
              <Pressable
                key={item.place_id}
                style={styles.suggestionRow}
                onPress={() => handleSelectSuggestion("destination", item)}
              >
                <Text style={styles.suggestionMain}>{item.main_text}</Text>
                {item.secondary_text ? (
                  <Text style={styles.suggestionSub}>{item.secondary_text}</Text>
                ) : null}
              </Pressable>
            ))}
          </View>
        )}

        {errorMessage ? (
          <View testID="home-error-banner" style={styles.errorBanner}>
            <Text style={styles.errorText}>{errorMessage}</Text>
          </View>
        ) : null}

        <Pressable
          testID="search-route-btn"
          style={[styles.primaryBtn, submitting && styles.btnDisabled]}
          onPress={handleSearchRoute}
          disabled={submitting}
        >
          {submitting ? (
            <ActivityIndicator color="#FFFFFF" />
          ) : (
            <Text style={styles.primaryBtnText}>Search Route</Text>
          )}
        </Pressable>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  content: { padding: spacing.lg, paddingTop: spacing.xl * 2 },
  brand: { fontSize: 30, fontWeight: "800", color: colors.primary, marginBottom: spacing.xs },
  tagline: { fontSize: 15, color: colors.textSecondary, marginBottom: spacing.lg },
  card: {
    backgroundColor: colors.surface,
    borderRadius: radius.lg,
    padding: spacing.lg,
    borderWidth: 1,
    borderColor: colors.border,
  },
  label: { fontSize: 13, fontWeight: "600", color: colors.text, marginBottom: spacing.xs },
  input: {
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radius.sm,
    paddingHorizontal: spacing.md,
    paddingVertical: 12,
    fontSize: 15,
    color: colors.text,
    backgroundColor: colors.background,
  },
  locationBtn: { marginTop: spacing.xs, alignSelf: "flex-start" },
  locationBtnText: { fontSize: 13, fontWeight: "600", color: colors.primary },
  suggestionsBox: {
    marginTop: spacing.xs,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radius.sm,
    backgroundColor: colors.surface,
  },
  suggestionRow: {
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: colors.border,
  },
  suggestionMain: { fontSize: 14, fontWeight: "600", color: colors.text },
  suggestionSub: { fontSize: 12, color: colors.textSecondary, marginTop: 2 },
  errorBanner: {
    marginTop: spacing.md,
    padding: spacing.sm,
    borderRadius: radius.sm,
    backgroundColor: "#FEE2E2",
  },
  errorText: { color: colors.danger, fontSize: 13 },
  primaryBtn: {
    marginTop: spacing.lg,
    backgroundColor: colors.primary,
    borderRadius: radius.md,
    paddingVertical: 14,
    alignItems: "center",
  },
  btnDisabled: { opacity: 0.7 },
  primaryBtnText: { color: "#FFFFFF", fontSize: 16, fontWeight: "700" },
});
