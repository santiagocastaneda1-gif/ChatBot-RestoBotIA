// En local usa el backend en localhost:8000. En Vercel, configura la
// variable de entorno VITE_API_URL con la URL pública del backend
// (ej: https://restobot-backend.vercel.app).
const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export async function getOrders() {
  const res = await fetch(`${BASE_URL}/orders`);
  if (!res.ok) throw new Error("No se pudieron cargar los pedidos");
  return res.json();
}

export async function updateOrderStatus(orderId, status) {
  const res = await fetch(`${BASE_URL}/orders/${orderId}/status`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status }),
  });
  if (!res.ok) throw new Error("No se pudo actualizar el estado");
  return res.json();
}

export async function getMenu() {
  const res = await fetch(`${BASE_URL}/menu`);
  if (!res.ok) throw new Error("No se pudo cargar el menú");
  return res.json();
}

export async function createProduct(product) {
  const res = await fetch(`${BASE_URL}/menu`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(product),
  });
  if (!res.ok) throw new Error("No se pudo crear el producto");
  return res.json();
}
