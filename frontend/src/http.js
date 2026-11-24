const env = import.meta.env || {};
const BASE_URL = (
  env.VITE_API_URL ||
  (env.PROD
    ? "https://chat-bot-resto-bot-ia-c3iu.vercel.app"
    : "http://localhost:8000")
).replace(/\/+$/, "");

export class BackendHttpError extends Error {
  constructor(status, detail) {
    super(`Backend (${status}): ${detail}`);
    this.name = "BackendHttpError";
    this.status = status;
  }
}

export async function backendFetch(path, options = {}) {
  let response;
  try {
    response = await fetch(`${BASE_URL}${path}`, options);
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error(
      `No se pudo conectar con el backend (${BASE_URL}). Revisa la conexión y CORS. Detalle: ${error.message}`,
      { cause: error },
    );
  }
  if (!response.ok) {
    const text = await response.text();
    let detail = text;
    try {
      const body = JSON.parse(text);
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail || body);
    } catch (error) {
      if (!(error instanceof SyntaxError)) throw error;
    }
    throw new BackendHttpError(response.status, detail || response.statusText || "Error sin detalle");
  }
  return response;
}

export async function backendJson(response) {
  if (!response.headers.get("content-type")?.includes("application/json")) {
    throw new Error("El backend no devolvió JSON. Comprueba que VITE_API_URL apunte al backend, no al frontend.");
  }
  return response.json();
}
