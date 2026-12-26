import React, { useEffect, useMemo, useState } from "react";
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { RouteProp, useNavigation, useRoute } from "@react-navigation/native";
import { NativeStackNavigationProp } from "@react-navigation/native-stack";

import { RootStackParamList } from "../navigation/RootNavigator";
import { getRestaurantsAlongRoute } from "../services/restaurantApi";
import { getRoute } from "../services/routeApi";
import { colors, radius, spacing } from "../theme";
import { Coordinates, RestaurantSummary, RouteResponse } from "../types/api";
import { decodePolyline, formatDistance, formatDuration } from "../utils/format";

type ScreenRouteProp = RouteProp<RootStackParamList, "RouteMap">;
type NavProp = NativeStackNavigationProp<RootStackParamList>;

function buildLeafletHtml(
  origin: Coordinates,
  destination: Coordinates,
  polyline: Coordinates[],
  restaurants: RestaurantSummary[]
): string {
  const safeJson = (val: unknown) => JSON.stringify(val).replace(/</g, "\\u003c");
  const routeCoords = polyline.length >= 2 ? polyline : [origin, destination];

  return `<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
  <style>
    html, body, #map { height: 100%; width: 100%; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
    .popup-title { font-weight: 700; font-size: 13px; margin-bottom: 2px; }
    .popup-meta { font-size: 12px; color: #4b5563; }
  </style>
</head>
<body>
  <div id="map"></div>
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <script>
    const origin = ${safeJson(origin)};
    const destination = ${safeJson(destination)};
    const routeCoords = ${safeJson(routeCoords.map((p) => [p.latitude, p.longitude]))};
    const restaurants = ${safeJson(
      restaurants.map((r) => ({
        name: r.name,
        lat: r.latitude,
        lng: r.longitude,
        rating: r.rating,
        detourDist: r.detour_status === "available" ? formatMeters(r.detour_distance_meters) : "Unavailable",
      }))
    )};

    function formatMeters(m) {
      if (m == null) return "Unavailable";
      return m < 1000 ? Math.round(m) + " m" : (m / 1000).toFixed(1) + " km";
    }

    const map = L.map("map");
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 18,
    }).addTo(map);

    const line = L.polyline(routeCoords, { color: "#E05A2B", weight: 5, opacity: 0.9 }).addTo(map);

    L.circleMarker([origin.latitude, origin.longitude], {
      radius: 8, fillColor: "#15803D", color: "#fff", weight: 2, fillOpacity: 1
    }).addTo(map).bindPopup("<div class='popup-title'>Origin</div>");

    L.circleMarker([destination.latitude, destination.longitude], {
      radius: 8, fillColor: "#DC2626", color: "#fff", weight: 2, fillOpacity: 1
    }).addTo(map).bindPopup("<div class='popup-title'>Destination</div>");

    restaurants.forEach((r) => {
      const ratingText = r.rating !== null ? "★ " + r.rating.toFixed(1) : "No rating";
      L.circleMarker([r.lat, r.lng], {
        radius: 7, fillColor: "#E05A2B", color: "#fff", weight: 2, fillOpacity: 0.95
      }).addTo(map).bindPopup(
        "<div class='popup-title'>" + r.name + "</div>" +
        "<div class='popup-meta'>" + ratingText + " · Detour: " + r.detourDist + "</div>"
      );
    });

    map.fitBounds(line.getBounds(), { padding: [32, 32] });
  </script>
</body>
</html>`;
}

function formatMeters(meters: number | null | undefined): string {
  if (meters === null || meters === undefined) return "Unavailable";
  return meters < 1000 ? `${Math.round(meters)} m` : `${(meters / 1000).toFixed(1)} km`;
}

export function RouteMapScreen() {
  const route = useRoute<ScreenRouteProp>();
  const navigation = useNavigation<NavProp>();
  const { routeId } = route.params;

  const [routeData, setRouteData] = useState<RouteResponse | null>(null);
  const [restaurants, setRestaurants] = useState<RestaurantSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        setLoading(true);
        const [data, nearby] = await Promise.all([
          getRoute(routeId),
          getRestaurantsAlongRoute({ routeId, limit: 20 }),
        ]);
        if (active) {
          setRouteData(data);
          setRestaurants(nearby.restaurants);
        }
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Failed to load route.");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [routeId]);

  const mapHtml = useMemo(() => {
    if (!routeData) return "";
    const decoded = decodePolyline(routeData.encoded_polyline);
    return buildLeafletHtml(routeData.origin, routeData.destination, decoded, restaurants);
  }, [routeData, restaurants]);

  if (loading) {
    return (
      <View style={styles.centered}>
        <ActivityIndicator size="large" color={colors.primary} />
        <Text style={styles.loadingText}>Loading interactive map & nearby restaurants...</Text>
      </View>
    );
  }

  if (error || !routeData) {
    return (
      <View style={styles.centered}>
        <Text style={styles.errorText}>{error || "Route unavailable."}</Text>
      </View>
    );
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <View style={styles.mapFrame}>
        {React.createElement("iframe", {
          title: "RouteBite Interactive Map",
          srcDoc: mapHtml,
          style: {
            width: "100%",
            height: 400,
            border: "none",
            display: "block",
          },
        })}
      </View>

      <View style={styles.summaryCard}>
        <View style={styles.statsRow}>
          <View>
            <Text style={styles.statLabel}>Distance</Text>
            <Text style={styles.statValue}>{formatDistance(routeData.distance_meters)}</Text>
          </View>
          <View>
            <Text style={styles.statLabel}>Est. Duration</Text>
            <Text style={styles.statValue}>{formatDuration(routeData.duration_seconds)}</Text>
          </View>
          <View>
            <Text style={styles.statLabel}>Stops Found</Text>
            <Text style={styles.statValue}>{restaurants.length}</Text>
          </View>
        </View>

        <Pressable
          style={styles.ctaButton}
          onPress={() => navigation.navigate("RestaurantResults", { routeId: routeData.route_id })}
        >
          <Text style={styles.ctaText}>Explore & Filter Restaurants</Text>
        </Pressable>
      </View>

      <Text style={styles.sectionTitle}>Stops Along Route</Text>
      {restaurants.map((rest) => (
        <Pressable
          key={rest.place_id}
          style={styles.stopCard}
          onPress={() =>
            navigation.navigate("RestaurantDetails", {
              placeId: rest.place_id,
              routeId: routeData.route_id,
            })
          }
        >
          <View style={styles.stopRow}>
            <Text style={styles.stopName}>{rest.name}</Text>
            <Text style={styles.stopRating}>
              {rest.rating !== null ? `★ ${rest.rating.toFixed(1)}` : "No rating"}
            </Text>
          </View>
          <Text style={styles.stopMeta}>
            {formatDistance(rest.distance_to_route_meters)} from route ·{" "}
            {rest.detour_status === "available"
              ? `+${formatDuration(rest.detour_duration_seconds)}`
              : "Detour unavailable"}
          </Text>
        </Pressable>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  content: { padding: spacing.lg, maxWidth: 920, width: "100%", alignSelf: "center" },
  centered: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
    padding: spacing.lg,
    backgroundColor: colors.background,
  },
  loadingText: { marginTop: spacing.sm, color: colors.textSecondary },
  errorText: { color: colors.danger, textAlign: "center", fontSize: 15 },
  mapFrame: {
    borderRadius: radius.lg,
    overflow: "hidden",
    borderWidth: 1,
    borderColor: colors.border,
    marginBottom: spacing.md,
    backgroundColor: colors.surface,
  },
  summaryCard: {
    backgroundColor: colors.surface,
    padding: spacing.lg,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.border,
    marginBottom: spacing.lg,
  },
  statsRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    marginBottom: spacing.md,
  },
  statLabel: { fontSize: 12, color: colors.textSecondary },
  statValue: { fontSize: 20, fontWeight: "700", color: colors.text },
  ctaButton: {
    backgroundColor: colors.primary,
    borderRadius: radius.md,
    paddingVertical: 14,
    alignItems: "center",
  },
  ctaText: { color: "#FFFFFF", fontSize: 15, fontWeight: "700" },
  sectionTitle: { fontSize: 17, fontWeight: "700", color: colors.text, marginBottom: spacing.sm },
  stopCard: {
    backgroundColor: colors.surface,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: colors.border,
    padding: spacing.md,
    marginBottom: spacing.sm,
  },
  stopRow: { flexDirection: "row", justifyContent: "space-between", marginBottom: 4 },
  stopName: { fontSize: 15, fontWeight: "700", color: colors.text },
  stopRating: { fontSize: 14, fontWeight: "600", color: colors.warning },
  stopMeta: { fontSize: 13, color: colors.textSecondary },
});
