import AsyncStorage from "@react-native-async-storage/async-storage";

const SESSION_KEY = "@routebite/anonymous_session_id";
let cachedSessionId: string | null = null;

function generateId(): string {
  const rand = () => Math.random().toString(16).slice(2, 10);
  return `rb_${Date.now().toString(16)}_${rand()}_${rand()}`;
}

export async function getSessionId(): Promise<string> {
  if (cachedSessionId) return cachedSessionId;
  try {
    const existing = await AsyncStorage.getItem(SESSION_KEY);
    if (existing) {
      cachedSessionId = existing;
      return existing;
    }
    const created = generateId();
    await AsyncStorage.setItem(SESSION_KEY, created);
    cachedSessionId = created;
    return created;
  } catch {
    const fallback = generateId();
    cachedSessionId = fallback;
    return fallback;
  }
}
