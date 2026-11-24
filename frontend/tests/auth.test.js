import assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { getMenu, registerRestaurant } from "../src/api.js";
import { supabase } from "../src/supabase.js";

const originalGetSession = supabase.auth.getSession;
const originalFetch = globalThis.fetch;
const originalLocalStorage = globalThis.localStorage;
afterEach(() => {
  supabase.auth.getSession = originalGetSession;
  globalThis.fetch = originalFetch;
  globalThis.localStorage = originalLocalStorage;
});

test("authenticated requests use the current Supabase token", async () => {
  globalThis.localStorage = {
    getItem: () => JSON.stringify({ token: "expired-token" }),
  };
  supabase.auth.getSession = async () => ({
    data: { session: { access_token: "refreshed-token" } }, error: null,
  });
  globalThis.fetch = async (url, options) => {
    assert.equal(options.headers.Authorization, "Bearer refreshed-token");
    return Response.json([]);
  };
  assert.deepEqual(await getMenu(), []);
});

test("Supabase session failures are propagated without calling the backend", async () => {
  const cause = new Error("session unavailable");
  supabase.auth.getSession = async () => ({ data: { session: null }, error: cause });
  globalThis.fetch = async () => { throw new Error("backend should not be called"); };
  await assert.rejects(getMenu(), (error) => error === cause);
});

test("registration uses the explicitly provided sign-up token", async () => {
  supabase.auth.getSession = async () => { throw new Error("session should not be read"); };
  globalThis.fetch = async (url, options) => {
    assert.equal(options.headers.Authorization, "Bearer signup-token");
    return Response.json({ restaurant_id: 1 });
  };
  assert.deepEqual(await registerRestaurant({}, "signup-token"), { restaurant_id: 1 });
});
