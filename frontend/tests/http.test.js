import assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { backendFetch, backendJson, BackendHttpError } from "../src/http.js";

const originalFetch = globalThis.fetch;
afterEach(() => { globalThis.fetch = originalFetch; });

test("connection errors retain their cause and identify the backend", async () => {
  const cause = new TypeError("Failed to fetch");
  globalThis.fetch = async () => { throw cause; };
  await assert.rejects(backendFetch("/public/restaurants"), (error) =>
    error.cause === cause && error.message.includes("Failed to fetch") && error.message.includes("backend"));
});

test("HTTP errors retain their status and server detail", async () => {
  globalThis.fetch = async () => new Response(JSON.stringify({ detail: "Restaurante no disponible" }), {
    status: 404, headers: { "content-type": "application/json" },
  });
  await assert.rejects(backendFetch("/public/restaurants/1/menu"), (error) =>
    error instanceof BackendHttpError && error.status === 404 && error.message.includes("Restaurante no disponible"));
  globalThis.fetch = async () => new Response("Internal Server Error", { status: 500 });
  await assert.rejects(backendFetch("/menu"), (error) =>
    error.status === 500 && error.message.includes("Internal Server Error"));
});

test("cancellation is not mistaken for a connection failure", async () => {
  const aborted = new DOMException("Aborted", "AbortError");
  globalThis.fetch = async () => { throw aborted; };
  await assert.rejects(backendFetch("/public/chat/stream"), (error) => error === aborted);
});

test("successful HTML is not mistaken for an API response", async () => {
  await assert.rejects(
    backendJson(new Response("<html></html>", { headers: { "content-type": "text/html" } })),
    /VITE_API_URL/,
  );
});
