import React, { useCallback, useState } from "react";
import {
  ActivityIndicator,
  FlatList,
  Pressable,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { useFocusEffect, useNavigation } from "@react-navigation/native";
import { NativeStackNavigationProp } from "@react-navigation/native-stack";

import { RootStackParamList } from "../navigation/RootNavigator";
import { listFavorites, removeFavorite } from "../services/restaurantApi";
import { colors, radius, spacing } from "../theme";
import { FavoriteItem } from "../types/api";
import { formatPriceLevel } from "../utils/format";

type NavProp = NativeStackNavigationProp<RootStackParamList>;

export function FavoritesScreen() {
  const navigation = useNavigation<NavProp>();
  const [favorites, setFavorites] = useState<FavoriteItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchFavorites = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await listFavorites();
      setFavorites(res.favorites);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load favorites.");
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      fetchFavorites();
    }, [fetchFavorites])
  );

  async function handleRemove(placeId: string) {
    try {
      await removeFavorite(placeId);
      setFavorites((prev) => prev.filter((item) => item.place_id !== placeId));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to remove favorite.");
    }
  }

  return (
    <View style={styles.container}>
      <Text style={styles.header}>Favorites</Text>

      {loading ? (
        <View style={styles.centered}>
          <ActivityIndicator size="large" color={colors.primary} />
        </View>
      ) : error ? (
        <View style={styles.centered}>
          <Text style={styles.errorText}>{error}</Text>
        </View>
      ) : favorites.length === 0 ? (
        <View style={styles.centered}>
          <Text style={styles.emptyTitle}>No saved restaurants yet</Text>
          <Text style={styles.emptySubtitle}>
            Tap "Save to Favorites" on any restaurant to keep it here for future trips.
          </Text>
        </View>
      ) : (
        <FlatList
          data={favorites}
          keyExtractor={(item) => item.place_id}
          contentContainerStyle={styles.listContent}
          renderItem={({ item }) => {
            const rest = item.restaurant;
            return (
              <Pressable
                style={styles.card}
                onPress={() =>
                  navigation.navigate("RestaurantDetails", { placeId: item.place_id })
                }
              >
                <View style={styles.row}>
                  <Text style={styles.name} numberOfLines={1}>
                    {rest?.name || item.place_id}
                  </Text>
                  <Pressable
                    testID={`remove-favorite-${item.place_id}`}
                    onPress={() => handleRemove(item.place_id)}
                  >
                    <Text style={styles.removeText}>Remove</Text>
                  </Pressable>
                </View>
                {rest ? (
                  <Text style={styles.meta}>
                    {rest.rating !== null ? `★ ${rest.rating.toFixed(1)}` : "No rating"} ·{" "}
                    {formatPriceLevel(rest.price_level)}
                  </Text>
                ) : null}
                {rest?.address ? (
                  <Text style={styles.address} numberOfLines={1}>
                    {rest.address}
                  </Text>
                ) : null}
              </Pressable>
            );
          }}
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background, paddingTop: spacing.xl * 1.5 },
  header: {
    fontSize: 26,
    fontWeight: "800",
    color: colors.text,
    paddingHorizontal: spacing.lg,
    marginBottom: spacing.sm,
  },
  listContent: { padding: spacing.md },
  centered: { flex: 1, justifyContent: "center", alignItems: "center", padding: spacing.lg },
  errorText: { color: colors.danger, textAlign: "center", fontSize: 15 },
  emptyTitle: { fontSize: 17, fontWeight: "700", color: colors.text, marginBottom: spacing.xs },
  emptySubtitle: { fontSize: 14, color: colors.textSecondary, textAlign: "center" },
  card: {
    backgroundColor: colors.surface,
    borderRadius: radius.md,
    padding: spacing.md,
    marginBottom: spacing.sm,
    borderWidth: 1,
    borderColor: colors.border,
  },
  row: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  name: { flex: 1, fontSize: 16, fontWeight: "700", color: colors.text, marginRight: spacing.sm },
  removeText: { fontSize: 13, fontWeight: "700", color: colors.danger },
  meta: { fontSize: 13, color: colors.textSecondary, marginTop: 4 },
  address: { fontSize: 12, color: colors.textSecondary, marginTop: 2 },
});
