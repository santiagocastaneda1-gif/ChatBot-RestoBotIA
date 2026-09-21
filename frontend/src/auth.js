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

  const response = await fetch(`${import.meta.env.VITE_API_URL || "http://localhost:8000"}/auth/me`, {
    headers: { Authorization: `Bearer ${data.session.access_token}` },
  });
  const profile = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(profile.detail || "No se pudo cargar el restaurante.");

  const session = {
    token: data.session.access_token,
    username: data.user.email,
    role: profile.role,
    restaurantId: profile.restaurant_id,
    restaurantName: profile.restaurant,
  };
  localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
  return session;
}

export function authHeaders() {
  const session = getSession();
  return session ? { Authorization: `Bearer ${session.token}` } : {};
}
