import { supabase } from "./supabase.js";
import { backendFetch, backendJson } from "./http.js";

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
  if (error) throw supabaseAuthError(error);
  if (!data.session) throw new Error("Supabase no devolvió una sesión activa.");

  const response = await backendFetch("/auth/me", {
    headers: { Authorization: `Bearer ${data.session.access_token}` },
  });
  const profile = await backendJson(response);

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

export function supabaseAuthError(error) {
  if (error.name === "AuthRetryableFetchError" || error.message === "Failed to fetch") {
    return new Error(`No se pudo conectar con Supabase Auth. Detalle: ${error.message}`, { cause: error });
  }
  return error;
}

export async function authHeaders() {
  const { data, error } = await supabase.auth.getSession();
  if (error) throw supabaseAuthError(error);
  return data.session ? { Authorization: `Bearer ${data.session.access_token}` } : {};
}
