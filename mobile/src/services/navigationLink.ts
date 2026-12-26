import { Alert, Linking, Platform } from "react-native";

export interface NavigateTarget {
  latitude: number;
  longitude: number;
  label?: string;
}

export function buildNavigationUrl(target: NavigateTarget): string {
  const destination = `${target.latitude},${target.longitude}`;
  return `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(
    destination
  )}&travelmode=driving`;
}

export async function openNavigation(target: NavigateTarget): Promise<boolean> {
  const url = buildNavigationUrl(target);
  try {
    const canOpen = await Linking.canOpenURL(url);
    if (canOpen) {
      await Linking.openURL(url);
      return true;
    }

    const fallbackUrl = Platform.select({
      ios: `http://maps.apple.com/?daddr=${target.latitude},${target.longitude}`,
      android: `geo:${target.latitude},${target.longitude}?q=${target.latitude},${target.longitude}`,
      default: url,
    });

    if (fallbackUrl && (await Linking.canOpenURL(fallbackUrl))) {
      await Linking.openURL(fallbackUrl);
      return true;
    }

    Alert.alert(
      "Navigation Unavailable",
      "No compatible maps application was found on this device."
    );
    return false;
  } catch {
    Alert.alert(
      "Navigation Failed",
      "Unable to open your maps application right now. Please try again."
    );
    return false;
  }
}
