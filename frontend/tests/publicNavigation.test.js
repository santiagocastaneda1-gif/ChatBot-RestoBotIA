import test from "node:test";
import assert from "node:assert/strict";
import { getPublicView, publicViewPath } from "../src/publicNavigation.js";

test("restaurant-specific navigation requests selection before opening the view", () => {
  for (const requested of ["menu", "cart", "chat"]) {
    assert.deepEqual(getPublicView("/explorar", `?vista=${requested}`, false), {
      requested, view: "restaurants", needsRestaurant: true,
    });
    assert.equal(
      getPublicView("/explorar", `?vista=${requested}`, true).view,
      requested === "chat" ? "menu" : requested,
    );
  }
});

test("tracking and unknown views resolve safely and keep navigable paths", () => {
  assert.equal(getPublicView("/pedido", "", false).view, "tracking");
  assert.equal(getPublicView("/explorar", "?vista=invalida", true).view, "restaurants");
  for (const view of ["restaurants", "menu", "cart", "tracking", "chat"]) {
    const url = new URL(publicViewPath(view), "https://example.test");
    const result = getPublicView(url.pathname, url.search, true);
    assert.equal(result.requested, view);
  }
});
