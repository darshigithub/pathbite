import React, { useCallback, useEffect, useState } from "react";
import {
  ActivityIndicator,
  FlatList,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { RouteProp, useNavigation, useRoute } from "@react-navigation/native";
import { NativeStackNavigationProp } from "@react-navigation/native-stack";

import { RestaurantCard } from "../components/RestaurantCard";
import { RootStackParamList } from "../navigation/RootNavigator";
import { getRestaurantsAlongRoute } from "../services/restaurantApi";
import { colors, radius, spacing } from "../theme";
import { RestaurantSummary, SortOption } from "../types/api";

type ScreenRouteProp = RouteProp<RootStackParamList, "RestaurantResults">;
type NavProp = NativeStackNavigationProp<RootStackParamList>;

const SORT_OPTIONS: { key: SortOption; label: string }[] = [
  { key: "distance_to_route", label: "Nearest" },
  { key: "detour_time", label: "Lowest Detour" },
  { key: "detour_distance", label: "Shortest Detour" },
  { key: "rating", label: "Top Rated" },
];

export function RestaurantResultsScreen() {
  const route = useRoute<ScreenRouteProp>();
  const navigation = useNavigation<NavProp>();
  const { routeId } = route.params;

  const [restaurants, setRestaurants] = useState<RestaurantSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [dataSource, setDataSource] = useState("mock");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [minRating, setMinRating] = useState<number | null>(null);
  const [foodPreference, setFoodPreference] = useState<"vegetarian" | "non_vegetarian" | "any">("any");
  const [priceLevel, setPriceLevel] = useState<number[]>([]);
  const [sortBy, setSortBy] = useState<SortOption>("distance_to_route");

  const hasActiveFilters = minRating !== null || foodPreference !== "any" || priceLevel.length > 0;

  const loadResults = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await getRestaurantsAlongRoute({
        routeId,
        minRating,
        foodPreference,
        priceLevel: priceLevel.length > 0 ? priceLevel : null,
        sortBy,
      });
      setRestaurants(res.restaurants);
      setTotal(res.total);
      setDataSource(res.data_source);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load restaurants.");
    } finally {
      setLoading(false);
    }
  }, [routeId, minRating, foodPreference, priceLevel, sortBy]);

  useEffect(() => {
    loadResults();
  }, [loadResults]);

  function togglePrice(level: number) {
    setPriceLevel((prev) =>
      prev.includes(level) ? prev.filter((item) => item !== level) : [...prev, level]
    );
  }

  function clearFilters() {
    setMinRating(null);
    setFoodPreference("any");
    setPriceLevel([]);
  }

  return (
    <View style={styles.container}>
      <View style={styles.controls}>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipRow}>
          <Pressable
            style={[styles.chip, minRating === 4 && styles.chipActive]}
            onPress={() => setMinRating(minRating === 4 ? null : 4)}
          >
            <Text style={[styles.chipText, minRating === 4 && styles.chipTextActive]}>4.0+ ★</Text>
          </Pressable>
          <Pressable
            style={[styles.chip, foodPreference === "vegetarian" && styles.chipActive]}
            onPress={() =>
              setFoodPreference(foodPreference === "vegetarian" ? "any" : "vegetarian")
            }
          >
            <Text style={[styles.chipText, foodPreference === "vegetarian" && styles.chipTextActive]}>
              Veg Only
            </Text>
          </Pressable>
          <Pressable
            style={[styles.chip, foodPreference === "non_vegetarian" && styles.chipActive]}
            onPress={() =>
              setFoodPreference(foodPreference === "non_vegetarian" ? "any" : "non_vegetarian")
            }
          >
            <Text
              style={[styles.chipText, foodPreference === "non_vegetarian" && styles.chipTextActive]}
            >
              Non-Veg
            </Text>
          </Pressable>
          {[1, 2, 3].map((lvl) => (
            <Pressable
              key={lvl}
              style={[styles.chip, priceLevel.includes(lvl) && styles.chipActive]}
              onPress={() => togglePrice(lvl)}
            >
              <Text style={[styles.chipText, priceLevel.includes(lvl) && styles.chipTextActive]}>
                {"$".repeat(lvl)}
              </Text>
            </Pressable>
          ))}
          {hasActiveFilters ? (
            <Pressable style={styles.clearChip} onPress={clearFilters} testID="clear-filters-btn">
              <Text style={styles.clearChipText}>Clear</Text>
            </Pressable>
          ) : null}
        </ScrollView>

        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipRow}>
          {SORT_OPTIONS.map((opt) => (
            <Pressable
              key={opt.key}
              style={[styles.sortChip, sortBy === opt.key && styles.sortChipActive]}
              onPress={() => setSortBy(opt.key)}
            >
              <Text style={[styles.sortText, sortBy === opt.key && styles.sortTextActive]}>
                {opt.label}
              </Text>
            </Pressable>
          ))}
        </ScrollView>

        <Text style={styles.summaryText}>
          {total} {total === 1 ? "restaurant" : "restaurants"} found
          {dataSource === "mock" ? " (mock sample data)" : ""}
        </Text>
      </View>

      {loading ? (
        <View style={styles.centered}>
          <ActivityIndicator size="large" color={colors.primary} />
        </View>
      ) : error ? (
        <View style={styles.centered}>
          <Text style={styles.errorText}>{error}</Text>
          <Pressable style={styles.retryBtn} onPress={loadResults}>
            <Text style={styles.retryText}>Retry</Text>
          </Pressable>
        </View>
      ) : restaurants.length === 0 ? (
        <View style={styles.centered}>
          <Text style={styles.emptyTitle}>No restaurants match your criteria</Text>
          <Text style={styles.emptySubtitle}>
            Try clearing filters or widening your search corridor.
          </Text>
          {hasActiveFilters ? (
            <Pressable style={styles.retryBtn} onPress={clearFilters}>
              <Text style={styles.retryText}>Clear Filters</Text>
            </Pressable>
          ) : null}
        </View>
      ) : (
        <FlatList
          data={restaurants}
          keyExtractor={(item) => item.place_id}
          contentContainerStyle={styles.listContent}
          renderItem={({ item }) => (
            <RestaurantCard
              restaurant={item}
              onPress={() =>
                navigation.navigate("RestaurantDetails", {
                  placeId: item.place_id,
                  routeId,
                })
              }
            />
          )}
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  controls: {
    backgroundColor: colors.surface,
    paddingTop: spacing.sm,
    paddingBottom: spacing.xs,
    borderBottomWidth: 1,
    borderBottomColor: colors.border,
  },
  chipRow: { paddingHorizontal: spacing.md, paddingBottom: spacing.xs, gap: spacing.xs },
  chip: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.background,
  },
  chipActive: { backgroundColor: colors.primary, borderColor: colors.primary },
  chipText: { fontSize: 13, fontWeight: "600", color: colors.text },
  chipTextActive: { color: "#FFFFFF" },
  clearChip: { paddingHorizontal: 12, paddingVertical: 6, justifyContent: "center" },
  clearChipText: { fontSize: 13, fontWeight: "700", color: colors.danger },
  sortChip: {
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: radius.sm,
    backgroundColor: colors.muted,
  },
  sortChipActive: { backgroundColor: "#1D1D1F" },
  sortText: { fontSize: 12, fontWeight: "600", color: colors.textSecondary },
  sortTextActive: { color: "#FFFFFF" },
  summaryText: {
    paddingHorizontal: spacing.md,
    paddingVertical: 4,
    fontSize: 12,
    color: colors.textSecondary,
  },
  listContent: { padding: spacing.md },
  centered: { flex: 1, justifyContent: "center", alignItems: "center", padding: spacing.lg },
  errorText: { color: colors.danger, fontSize: 15, textAlign: "center", marginBottom: spacing.md },
  emptyTitle: { fontSize: 17, fontWeight: "700", color: colors.text, marginBottom: spacing.xs },
  emptySubtitle: { fontSize: 14, color: colors.textSecondary, textAlign: "center", marginBottom: spacing.md },
  retryBtn: {
    backgroundColor: colors.primary,
    paddingHorizontal: spacing.lg,
    paddingVertical: 10,
    borderRadius: radius.md,
  },
  retryText: { color: "#FFFFFF", fontWeight: "700" },
});
