import React, { useEffect, useState } from "react";
import {
  ActivityIndicator,
  Image,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { RouteProp, useRoute } from "@react-navigation/native";

import { RootStackParamList } from "../navigation/RootNavigator";
import { openNavigation } from "../services/navigationLink";
import {
  addFavorite,
  getRestaurantDetails,
  listFavorites,
  removeFavorite,
  resolvePhotoUrl,
} from "../services/restaurantApi";
import { colors, radius, spacing } from "../theme";
import { RestaurantDetailsResponse } from "../types/api";
import { formatPriceLevel } from "../utils/format";

type ScreenRouteProp = RouteProp<RootStackParamList, "RestaurantDetails">;

export function RestaurantDetailsScreen() {
  const route = useRoute<ScreenRouteProp>();
  const { placeId } = route.params;

  const [details, setDetails] = useState<RestaurantDetailsResponse | null>(null);
  const [isFavorite, setIsFavorite] = useState(false);
  const [savingFav, setSavingFav] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        setLoading(true);
        const data = await getRestaurantDetails(placeId);
        if (!active) return;
        setDetails(data);
        try {
          const favs = await listFavorites();
          if (active) {
            setIsFavorite(favs.favorites.some((f) => f.place_id === placeId));
          }
        } catch {
          // Non-blocking: favorite status can fail without hiding details.
        }
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Failed to load details.");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [placeId]);

  async function handleToggleFavorite() {
    if (!details || savingFav) return;
    setSavingFav(true);
    try {
      if (isFavorite) {
        await removeFavorite(details.place_id);
        setIsFavorite(false);
      } else {
        await addFavorite(details.place_id);
        setIsFavorite(true);
      }
    } catch {
      // Keep current state on failure
    } finally {
      setSavingFav(false);
    }
  }

  async function handleNavigate() {
    if (!details) return;
    await openNavigation({
      latitude: details.latitude,
      longitude: details.longitude,
      label: details.name,
    });
  }

  if (loading) {
    return (
      <View style={styles.centered}>
        <ActivityIndicator size="large" color={colors.primary} />
      </View>
    );
  }

  if (error || !details) {
    return (
      <View style={styles.centered}>
        <Text style={styles.errorText}>{error || "Restaurant details unavailable."}</Text>
      </View>
    );
  }

  const dietaryLabel =
    details.food_preference === "vegetarian"
      ? "Vegetarian"
      : details.food_preference === "non_vegetarian"
      ? "Non-Vegetarian"
      : "Unknown";

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      {details.photo_urls.length > 0 ? (
        <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.photoRow}>
          {details.photo_urls.map((url, idx) => (
            <Image
              key={`${details.place_id}-photo-${idx}`}
              source={{ uri: resolvePhotoUrl(url) }}
              style={styles.photo}
              resizeMode="cover"
            />
          ))}
        </ScrollView>
      ) : null}

      <View style={styles.card}>
        <Text style={styles.name}>{details.name}</Text>

        <View style={styles.statsRow}>
          <Text style={styles.rating}>
            {details.rating !== null ? `★ ${details.rating.toFixed(1)}` : "Rating unavailable"}
            {details.review_count !== null ? ` (${details.review_count} reviews)` : ""}
          </Text>
          <Text style={styles.price}>{formatPriceLevel(details.price_level)}</Text>
        </View>

        {details.cuisines.length > 0 ? (
          <Text style={styles.sectionValue}>{details.cuisines.join(" · ")}</Text>
        ) : null}

        <View style={styles.infoBlock}>
          <Text style={styles.sectionLabel}>Dietary Info</Text>
          <Text style={styles.sectionValue}>{dietaryLabel}</Text>
        </View>

        <View style={styles.infoBlock}>
          <Text style={styles.sectionLabel}>Address</Text>
          <Text style={styles.sectionValue}>{details.address || "Address unavailable"}</Text>
        </View>

        <View style={styles.infoBlock}>
          <Text style={styles.sectionLabel}>Contact</Text>
          <Text style={styles.sectionValue}>{details.phone_number || "Not provided"}</Text>
        </View>

        <View style={styles.infoBlock}>
          <Text style={styles.sectionLabel}>Opening Hours</Text>
          {details.opening_hours && details.opening_hours.length > 0 ? (
            details.opening_hours.map((line, idx) => (
              <Text key={idx} style={styles.sectionValue}>
                {line}
              </Text>
            ))
          ) : (
            <Text style={styles.sectionValue}>Not provided</Text>
          )}
        </View>

        {details.attribution ? (
          <Text style={styles.attribution}>Source: {details.attribution}</Text>
        ) : null}
      </View>

      <View style={styles.actions}>
        <Pressable testID="navigate-btn" style={styles.primaryBtn} onPress={handleNavigate}>
          <Text style={styles.primaryBtnText}>Navigate</Text>
        </Pressable>

        <Pressable
          testID="favorite-toggle-btn"
          style={[styles.secondaryBtn, isFavorite && styles.secondaryBtnActive]}
          onPress={handleToggleFavorite}
          disabled={savingFav}
        >
          <Text style={[styles.secondaryBtnText, isFavorite && styles.secondaryBtnTextActive]}>
            {isFavorite ? "Saved in Favorites" : "Save to Favorites"}
          </Text>
        </Pressable>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  content: { padding: spacing.md, paddingBottom: spacing.xl },
  centered: { flex: 1, justifyContent: "center", alignItems: "center", padding: spacing.lg },
  errorText: { color: colors.danger, textAlign: "center", fontSize: 15 },
  photoRow: { marginBottom: spacing.md },
  photo: { width: 260, height: 170, borderRadius: radius.md, marginRight: spacing.sm, backgroundColor: colors.muted },
  card: {
    backgroundColor: colors.surface,
    borderRadius: radius.lg,
    padding: spacing.lg,
    borderWidth: 1,
    borderColor: colors.border,
  },
  name: { fontSize: 22, fontWeight: "800", color: colors.text, marginBottom: spacing.xs },
  statsRow: { flexDirection: "row", justifyContent: "space-between", marginBottom: spacing.sm },
  rating: { fontSize: 14, fontWeight: "600", color: colors.warning },
  price: { fontSize: 14, fontWeight: "700", color: colors.text },
  infoBlock: { marginTop: spacing.md },
  sectionLabel: { fontSize: 12, fontWeight: "700", color: colors.textSecondary, marginBottom: 2 },
  sectionValue: { fontSize: 14, color: colors.text, lineHeight: 20 },
  attribution: { marginTop: spacing.md, fontSize: 12, color: colors.textSecondary, fontStyle: "italic" },
  actions: { marginTop: spacing.lg, gap: spacing.sm },
  primaryBtn: {
    backgroundColor: colors.primary,
    borderRadius: radius.md,
    paddingVertical: 14,
    alignItems: "center",
  },
  primaryBtnText: { color: "#FFFFFF", fontSize: 16, fontWeight: "700" },
  secondaryBtn: {
    borderWidth: 1,
    borderColor: colors.primary,
    borderRadius: radius.md,
    paddingVertical: 14,
    alignItems: "center",
    backgroundColor: colors.surface,
  },
  secondaryBtnActive: { backgroundColor: "#FFF1EC" },
  secondaryBtnText: { color: colors.primary, fontSize: 15, fontWeight: "700" },
  secondaryBtnTextActive: { color: colors.primaryDark },
});
