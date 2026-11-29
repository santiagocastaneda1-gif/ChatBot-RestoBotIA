import { authHeaders, clearSession } from "./auth.js";
import { backendFetch, backendJson, BackendHttpError } from "./http.js";

async function request(path, options = {}) {
  try {
    const res = await backendFetch(path, {
      ...options,
      headers: { ...await authHeaders(), ...(options.headers || {}) },
    });
    return backendJson(res);
  } catch (error) {
    if (error instanceof BackendHttpError && error.status === 401) {
      clearSession();
      window.location.reload();
      throw new Error("Sesión vencida, inicia sesión de nuevo.", { cause: error });
    }
    throw error;
  }
}

export const getOrders = () => request("/orders");

export const archiveOrderHistory = (orderIds) =>
  request("/orders/history/archive", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ order_ids: orderIds }),
  });

export const getMenu = () => request("/menu");

export const getStats = () => request("/orders/stats/summary");

export const getHandoffQueue = () => request("/conversations/inbox");
export const getConversationMessages = (sessionId) => request(`/conversations/${encodeURIComponent(sessionId)}/messages`);
export const claimConversation = (sessionId) => request(`/conversations/${encodeURIComponent(sessionId)}/claim`, { method: "POST" });
export const sendStaffMessage = (sessionId, content) => request(`/conversations/${encodeURIComponent(sessionId)}/messages`, {
  method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ content }),
});
export const closeConversation = (sessionId) => request(`/conversations/${encodeURIComponent(sessionId)}/close`, { method: "POST" });
export const resolveHandoff = (phone) => request(`/conversations/${encodeURIComponent(phone)}/resolve`, { method: "POST" });

export const getPublicConversation = async (sessionId) =>
  backendJson(await backendFetch(`/conversations/public/${encodeURIComponent(sessionId)}`));
export const sendPublicHumanMessage = async (sessionId, content) =>
  backendJson(await backendFetch(`/conversations/public/${encodeURIComponent(sessionId)}/messages`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ content }),
  }));

export const createProduct = (product) =>
  request("/menu", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(product),
  });

export const registerRestaurant = async (registration, accessToken) =>
  backendFetch("/auth/register", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : await authHeaders()),
    },
    body: JSON.stringify(registration),
  }).then(backendJson);

export const deleteAccount = () =>
  request("/auth/me", { method: "DELETE" });

export const updateRestaurantSettings = (settings) =>
  request("/auth/restaurant", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(settings),
  });

export const getPublicRestaurants = async () => {
  return backendJson(await backendFetch("/public/restaurants"));
};

export const getPublicMenu = async (restaurantId) => {
  return backendJson(await backendFetch(`/public/restaurants/${restaurantId}/menu`));
};

export const createPublicOrder = async (order) => {
  const res = await backendFetch("/orders", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(order),
  });
  return backendJson(res);
};

export const trackPublicOrder = async (trackingToken) => {
  const res = await backendFetch("/public/orders/lookup", {
    method: "POST",
    headers: { "X-Order-Token": trackingToken },
  });
  return backendJson(res);
};

export const sendPublicChatMessage = async ({ restaurantId, message, sessionId }) => {
  const res = await backendFetch("/public/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      restaurant_id: restaurantId,
      message,
      session_id: sessionId,
    }),
  });
  return backendJson(res);
};

export const streamPublicChatMessage = async ({ restaurantId, message, sessionId, cart, trackingToken, productId, signal, onChunk }) => {
  const started = performance.now();
  const res = await backendFetch("/public/chat/stream", {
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
  const res = await backendFetch("/orders/payment", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Order-Token": trackingToken },
    body: JSON.stringify(payment),
  });
  return backendJson(res);
};

export const confirmDelivery = async (trackingToken) => {
  const res = await backendFetch(
    "/orders/confirm-delivery",
    {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Order-Token": trackingToken },
      body: JSON.stringify({ tracking_token: trackingToken }),
    },
  );
  return backendJson(res);
};

export const getOrderNotifications = async (trackingToken) => {
  const res = await backendFetch(
    "/public/orders/notifications",
    { method: "POST", headers: { "X-Order-Token": trackingToken } },
  );
  return backendJson(res);
};
