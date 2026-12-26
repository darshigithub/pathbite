import React from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";

import { colors, radius, spacing } from "../theme";
import { RestaurantSummary } from "../types/api";
import { formatDistance, formatDuration, formatPriceLevel } from "../utils/format";

interface Props {
  restaurant: RestaurantSummary;
  onPress: () => void;
}

export function RestaurantCard({ restaurant, onPress }: Props) {
  const detourLabel =
    restaurant.detour_status === "available"
      ? `+${formatDistance(restaurant.detour_distance_meters)} · +${formatDuration(
          restaurant.detour_duration_seconds
        )}`
      : restaurant.detour_status === "skipped"
      ? "Detour not calculated"
      : "Detour unavailable";

  const dietaryBadge =
    restaurant.food_preference === "vegetarian"
      ? { text: "Veg", bg: "#DCFCE7", fg: "#166534" }
      : restaurant.food_preference === "non_vegetarian"
      ? { text: "Non-Veg", bg: "#FEE2E2", fg: "#991B1B" }
      : { text: "Dietary: Unknown", bg: colors.muted, fg: colors.textSecondary };

  return (
    <Pressable style={styles.card} onPress={onPress} testID={`restaurant-card-${restaurant.place_id}`}>
      <View style={styles.headerRow}>
        <Text style={styles.name} numberOfLines={1}>
          {restaurant.name}
        </Text>
        <Text style={styles.rating}>
          {restaurant.rating !== null ? `★ ${restaurant.rating.toFixed(1)}` : "No rating"}
        </Text>
      </View>

      {restaurant.cuisines.length > 0 ? (
        <Text style={styles.cuisines} numberOfLines={1}>
          {restaurant.cuisines.join(" · ")}
        </Text>
      ) : null}

      <View style={styles.metaRow}>
        <Text style={styles.metaText}>{formatPriceLevel(restaurant.price_level)}</Text>
        <Text style={styles.dot}>•</Text>
        <Text style={styles.metaText}>{formatDistance(restaurant.distance_to_route_meters)} from route</Text>
      </View>

      <View style={styles.footerRow}>
        <Text style={styles.detourText}>{detourLabel}</Text>
        <View style={[styles.badge, { backgroundColor: dietaryBadge.bg }]}>
          <Text style={[styles.badgeText, { color: dietaryBadge.fg }]}>{dietaryBadge.text}</Text>
        </View>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: colors.surface,
    borderRadius: radius.md,
    padding: spacing.md,
    marginBottom: spacing.sm,
    borderWidth: 1,
    borderColor: colors.border,
  },
  headerRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 4,
  },
  name: { flex: 1, fontSize: 16, fontWeight: "700", color: colors.text, marginRight: spacing.sm },
  rating: { fontSize: 14, fontWeight: "600", color: colors.warning },
  cuisines: { fontSize: 13, color: colors.textSecondary, marginBottom: spacing.xs },
  metaRow: { flexDirection: "row", alignItems: "center", marginBottom: spacing.sm },
  metaText: { fontSize: 13, color: colors.textSecondary },
  dot: { marginHorizontal: spacing.xs, color: colors.textSecondary },
  footerRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  detourText: { fontSize: 13, fontWeight: "600", color: colors.primaryDark },
  badge: { paddingHorizontal: 8, paddingVertical: 3, borderRadius: radius.pill },
  badgeText: { fontSize: 11, fontWeight: "600" },
});
