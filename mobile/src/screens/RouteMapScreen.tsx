import React, { useEffect, useMemo, useState } from "react";
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from "react-native";
import MapView, { Marker, Polyline } from "react-native-maps";
import { RouteProp, useNavigation, useRoute } from "@react-navigation/native";
import { NativeStackNavigationProp } from "@react-navigation/native-stack";

import { RootStackParamList } from "../navigation/RootNavigator";
import { getRestaurantsAlongRoute } from "../services/restaurantApi";
import { getRoute } from "../services/routeApi";
import { colors, radius, spacing } from "../theme";
import { RestaurantSummary, RouteResponse } from "../types/api";
import { decodePolyline, formatDistance, formatDuration } from "../utils/format";

type ScreenRouteProp = RouteProp<RootStackParamList, "RouteMap">;
type NavProp = NativeStackNavigationProp<RootStackParamList>;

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

  const polylineCoords = useMemo(
    () => (routeData ? decodePolyline(routeData.encoded_polyline) : []),
    [routeData]
  );

  const initialRegion = useMemo(() => {
    if (!routeData) return undefined;
    const midLat = (routeData.origin.latitude + routeData.destination.latitude) / 2;
    const midLng = (routeData.origin.longitude + routeData.destination.longitude) / 2;
    const latDelta = Math.max(0.08, Math.abs(routeData.origin.latitude - routeData.destination.latitude) * 1.4);
    const lngDelta = Math.max(0.08, Math.abs(routeData.origin.longitude - routeData.destination.longitude) * 1.4);
    return {
      latitude: midLat,
      longitude: midLng,
      latitudeDelta: latDelta,
      longitudeDelta: lngDelta,
    };
  }, [routeData]);

  if (loading) {
    return (
      <View style={styles.centered}>
        <ActivityIndicator size="large" color={colors.primary} />
        <Text style={styles.loadingText}>Loading route map & nearby restaurants...</Text>
      </View>
    );
  }

  if (error || !routeData || !initialRegion) {
    return (
      <View style={styles.centered}>
        <Text style={styles.errorText}>{error || "Route unavailable."}</Text>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <MapView style={styles.map} initialRegion={initialRegion}>
        <Marker coordinate={routeData.origin} title="Origin" pinColor="#15803D" />
        <Marker coordinate={routeData.destination} title="Destination" pinColor="#DC2626" />
        {polylineCoords.length >= 2 && (
          <Polyline
            coordinates={polylineCoords}
            strokeColor={colors.primary}
            strokeWidth={4}
          />
        )}
        {restaurants.map((rest) => (
          <Marker
            key={rest.place_id}
            coordinate={{ latitude: rest.latitude, longitude: rest.longitude }}
            title={rest.name}
            description={rest.rating !== null ? `Rating: ${rest.rating.toFixed(1)}` : "No rating"}
            pinColor="#E05A2B"
            onCalloutPress={() =>
              navigation.navigate("RestaurantDetails", {
                placeId: rest.place_id,
                routeId: routeData.route_id,
              })
            }
          />
        ))}
      </MapView>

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
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  map: { flex: 1 },
  centered: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
    padding: spacing.lg,
    backgroundColor: colors.background,
  },
  loadingText: { marginTop: spacing.sm, color: colors.textSecondary },
  errorText: { color: colors.danger, textAlign: "center", fontSize: 15 },
  summaryCard: {
    backgroundColor: colors.surface,
    padding: spacing.md,
    borderTopLeftRadius: radius.lg,
    borderTopRightRadius: radius.lg,
    borderTopWidth: 1,
    borderColor: colors.border,
  },
  statsRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    marginBottom: spacing.md,
  },
  statLabel: { fontSize: 12, color: colors.textSecondary },
  statValue: { fontSize: 18, fontWeight: "700", color: colors.text },
  ctaButton: {
    backgroundColor: colors.primary,
    borderRadius: radius.md,
    paddingVertical: 14,
    alignItems: "center",
  },
  ctaText: { color: "#FFFFFF", fontSize: 15, fontWeight: "700" },
});
