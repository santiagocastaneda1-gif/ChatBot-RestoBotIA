import { authHeaders, clearSession } from "./auth.js";

// En local usa el backend en localhost:8000. En Vercel, configura la
// variable de entorno VITE_API_URL con la URL pública del backend
// (ej: https://restobot-backend.vercel.app).
const BASE_URL =
  import.meta.env.VITE_API_URL ||
  (import.meta.env.PROD
    ? "https://chat-bot-resto-bot-ia-c3iu.vercel.app"
    : "http://localhost:8000");

async function request(path, options = {}) {
  const res = await fetch(`${BASE_URL}${path}`, {
    ...options,
    headers: { ...authHeaders(), ...(options.headers || {}) },
  });
  if (res.status === 401) {
    clearSession();
    window.location.reload();
    throw new Error("Sesión vencida, inicia sesión de nuevo.");
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Ocurrió un error al hablar con el servidor.");
  }
  return res.json();
}

export const getOrders = () => request("/orders");

export const updateOrderStatus = (orderId, status) =>
  request(`/orders/${orderId}/status`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status }),
  });

export const getMenu = () => request("/menu");

export const getStats = () => request("/orders/stats/summary");

export const getHandoffQueue = () => request("/conversations/handoff-queue");

export const resolveHandoff = (phone) => request(`/conversations/${phone}/resolve`, { method: "POST" });

export const createProduct = (product) =>
  request("/menu", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(product),
  });

export const registerRestaurant = (registration, accessToken) =>
  fetch(`${BASE_URL}/auth/register`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : authHeaders()),
    },
    body: JSON.stringify(registration),
  }).then(async (res) => {
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || "No se pudo crear el espacio.");
    return data;
  });

export const deleteAccount = () =>
  request("/auth/me", { method: "DELETE" });

export const updateRestaurantSettings = (settings) =>
  request("/auth/restaurant", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(settings),
  });

export const getPublicRestaurants = async () => {
  const res = await fetch(`${BASE_URL}/public/restaurants`);
  if (!res.ok) throw new Error("No se pudieron cargar los restaurantes.");
  return res.json();
};

export const getPublicMenu = async (restaurantId) => {
  const res = await fetch(`${BASE_URL}/public/restaurants/${restaurantId}/menu`);
  if (!res.ok) throw new Error("No se pudo cargar el menú.");
  return res.json();
};

export const createPublicOrder = async (order) => {
  const res = await fetch(`${BASE_URL}/orders`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(order),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "No se pudo crear el pedido.");
  return data;
};

export const trackPublicOrder = async (trackingToken) => {
  const res = await fetch(`${BASE_URL}/public/orders/${encodeURIComponent(trackingToken)}/lookup`, {
    method: "POST",
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "No se encontró el pedido.");
  return data;
};

export const sendPublicChatMessage = async ({ restaurantId, message, sessionId }) => {
  const res = await fetch(`${BASE_URL}/public/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      restaurant_id: restaurantId,
      message,
      session_id: sessionId,
    }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "No se pudo responder al mensaje.");
  return data;
};

export const streamPublicChatMessage = async ({ restaurantId, message, sessionId, cart, trackingToken, productId, signal, onChunk }) => {
  const started = performance.now();
  const res = await fetch(`${BASE_URL}/public/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
    body: JSON.stringify({
      restaurant_id: restaurantId, message, session_id: sessionId,
      cart: cart.map((item) => ({ product_id: item.id, quantity: item.quantity })),
      tracking_token: trackingToken || null,
      product_id: productId || null,
    }),
    signal,
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.detail || "No se pudo responder al mensaje.");
  }
  if (!res.body || !res.headers.get("content-type")?.includes("text/event-stream")) {
    throw new Error("El servidor no pudo iniciar la respuesta en vivo.");
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let result = null;
  try {
    while (true) {
      const { value, done } = await reader.read();
      buffer = (buffer + decoder.decode(value, { stream: !done })).replace(/\r\n/g, "\n");
      let end;
      while ((end = buffer.indexOf("\n\n")) !== -1) {
        const event = buffer.slice(0, end);
        buffer = buffer.slice(end + 2);
        const name = event.split("\n").find((line) => line.startsWith("event:"))?.slice(6).trim();
        const data = event.split("\n").filter((line) => line.startsWith("data:"))
          .map((line) => line.slice(5).trimStart()).join("\n");
        if (!data) continue;
        let payload;
        try {
          payload = JSON.parse(data);
        } catch {
          throw new Error("El servidor envió una respuesta inválida.");
        }
        if (name === "chunk") {
          if (typeof payload.text !== "string") throw new Error("El servidor envió una respuesta inválida.");
          onChunk(payload.text);
        }
        if (name === "error") throw new Error(payload.detail || "No se pudo responder al mensaje.");
        if (name === "done") result = payload;
      }
      if (done) break;
    }
    if (!result || typeof result.session_id !== "string") {
      throw new Error("La conexión se interrumpió antes de completar la respuesta.");
    }
    console.info("chat_stage=frontend_complete request_id=" + result.request_id +
      " elapsed_ms=" + (performance.now() - started).toFixed(1));
    return result;
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
};

export const updateProduct = (productId, product) =>
  request(`/menu/${productId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(product),
  });

export const deleteProduct = (productId) =>
  request(`/menu/${productId}`, { method: "DELETE" });

export const simulatePayment = async (trackingToken, payment) => {
  const res = await fetch(`${BASE_URL}/orders/${encodeURIComponent(trackingToken)}/payment`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payment),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "No se pudo procesar el pago.");
  return data;
};

export const confirmDelivery = async (trackingToken) => {
  const res = await fetch(
    `${BASE_URL}/orders/${encodeURIComponent(trackingToken)}/confirm-delivery`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tracking_token: trackingToken }),
    },
  );
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "No se pudo confirmar la recepción.");
  return data;
};

export const getOrderNotifications = async (trackingToken) => {
  const res = await fetch(
    `${BASE_URL}/public/orders/${encodeURIComponent(trackingToken)}/notifications`,
  );
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "No se pudieron cargar las notificaciones.");
  return data;
};
