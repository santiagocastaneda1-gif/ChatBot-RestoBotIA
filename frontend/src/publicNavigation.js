export function getPublicView(pathname, search, hasRestaurant) {
  const requested = pathname.startsWith("/pedido")
    ? "tracking" : new URLSearchParams(search).get("vista") || "restaurants";
  const needsRestaurant = ["menu", "cart", "chat"].includes(requested);
  const view = needsRestaurant
    ? (hasRestaurant ? (requested === "chat" ? "menu" : requested) : "restaurants")
    : requested === "tracking" ? "tracking" : "restaurants";
  return { requested, view, needsRestaurant };
}

export function publicViewPath(view) {
  if (view === "tracking") return "/pedido";
  if (view === "restaurants") return "/explorar";
  return `/explorar?vista=${view}`;
}
