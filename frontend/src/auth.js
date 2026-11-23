import { supabase } from "./supabase.js";

const STORAGE_KEY = "restobot_session";

export function getSession() {
  const raw = localStorage.getItem(STORAGE_KEY);
  return raw ? JSON.parse(raw) : null;
}

export function clearSession() {
  localStorage.removeItem(STORAGE_KEY);
  void supabase.auth.signOut();
}

export async function login(email, password) {
  const { data, error } = await supabase.auth.signInWithPassword({ email, password });
  if (error) throw new Error(error.message || "Usuario o contraseña incorrectos");
  if (!data.session) throw new Error("Supabase no devolvió una sesión activa.");

  const apiUrl =
    import.meta.env.VITE_API_URL ||
    (import.meta.env.PROD
      ? "https://chat-bot-resto-bot-ia-c3iu.vercel.app"
      : "http://localhost:8000");
  let response;
  try {
    response = await fetch(`${apiUrl}/auth/me`, {
      headers: { Authorization: `Bearer ${data.session.access_token}` },
    });
  } catch {
    throw new Error(
      "No se pudo contactar el backend. Revisa VITE_API_URL y que el backend esté desplegado."
    );
  }
  const profile = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(
      profile.detail
        ? `Backend (${response.status}): ${profile.detail}`
        : `El backend respondió con estado ${response.status}.`
    );
  }

  const session = {
    token: data.session.access_token,
    username: data.user.email,
    role: profile.role,
    restaurantId: profile.restaurant_id,
    restaurantName: profile.restaurant,
    isActive: profile.is_active,
    description: profile.description,
    logoUrl: profile.logo_url,
  };
  localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
  return session;
}

export function authHeaders() {
  const session = getSession();
  return session ? { Authorization: `Bearer ${session.token}` } : {};
}
