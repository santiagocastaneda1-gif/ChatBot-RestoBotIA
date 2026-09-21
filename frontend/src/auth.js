const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
const STORAGE_KEY = "restobot_session";

export function getSession() {
  const raw = localStorage.getItem(STORAGE_KEY);
  return raw ? JSON.parse(raw) : null;
}

export function clearSession() {
  localStorage.removeItem(STORAGE_KEY);
}

export async function login(username, password) {
  const body = new URLSearchParams({ username, password });
  const res = await fetch(`${BASE_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Usuario o contraseña incorrectos");
  }
  const data = await res.json();
  const session = {
    token: data.access_token,
    username: data.username,
    role: data.role,
    restaurantId: data.restaurant_id,
    restaurantName: data.restaurant,
  };
  localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
  return session;
}

export function authHeaders() {
  const session = getSession();
  if (!session) return {};
  return { Authorization: "Bearer " + session.token };
}
