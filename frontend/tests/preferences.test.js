import test from "node:test";
import assert from "node:assert/strict";
import { getLanguage, getTheme, setLanguage, setTheme, t } from "../src/preferences.js";

test("language and theme preferences persist and translate interface copy", () => {
  const values = new Map();
  const events = [];
  globalThis.localStorage = {
    getItem: (key) => values.get(key) ?? null,
    setItem: (key, value) => values.set(key, value),
  };
  globalThis.document = { documentElement: { dataset: {} } };
  globalThis.window = { dispatchEvent: (event) => events.push(event.type) };

  assert.equal(t("Pedidos"), "Pedidos");
  setLanguage("en");
  assert.equal(getLanguage(), "en");
  assert.equal(document.documentElement.lang, "en");
  assert.equal(t("Pedidos"), "Orders");
  assert.equal(t("Confirmar pedido"), "Confirm order");
  assert.equal(t("Texto del restaurante"), "Texto del restaurante");
  setTheme("dark");
  assert.equal(getTheme(), "dark");
  assert.equal(document.documentElement.dataset.theme, "dark");
  setLanguage("es");
  setTheme("light");
  assert.equal(t("Pedidos"), "Pedidos");
  assert.equal(document.documentElement.dataset.theme, "light");
  assert.equal(events.length, 4);
});
