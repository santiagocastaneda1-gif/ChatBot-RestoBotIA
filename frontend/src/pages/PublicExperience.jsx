import { useEffect, useMemo, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import {
  createPublicOrder,
  getPublicMenu,
  getPublicRestaurants,
  streamPublicChatMessage,
  trackPublicOrder,
  simulatePayment,
  confirmDelivery,
  getOrderNotifications,
  getPublicConversation,
  sendPublicHumanMessage,
} from "../api.js";
import PublicHeader from "../components/PublicHeader.jsx";
import { t, usePreferences } from "../preferences.js";
import { getPublicView, publicViewPath } from "../publicNavigation.js";
import { formatMoney } from "../utils/money.js";

const money = formatMoney;
const PUBLIC_STORAGE = "restobot_public_orders_v1";
const CART_PREFIX = "restobot_cart_";
const ASSISTANT_INTRO_KEY = "restobot_assistant_intro_seen";

function storedOrders() {
  try {
    const data = JSON.parse(localStorage.getItem(PUBLIC_STORAGE) || "[]");
    return Array.isArray(data) ? data.filter((item) => item?.token && item?.restaurantId) : [];
  } catch {
    return [];
  }
}

function storedCart(id) {
  try {
    const data = JSON.parse(localStorage.getItem(`${CART_PREFIX}${id}`) || "[]");
    return Array.isArray(data) ? data : [];
  } catch {
    return [];
  }
}

function newToken() {
  return Array.from(crypto.getRandomValues(new Uint8Array(32)), (byte) =>
    byte.toString(16).padStart(2, "0")).join("");
}

function reconcileCart(cart, menu) {
  return cart.map((item) => {
    const current = menu.find((product) => product.id === item.id);
    return current ? { ...current, quantity: item.quantity, unavailable: false } : { ...item, unavailable: true };
  });
}

export default function PublicExperiencePage() {
  usePreferences();
  const location = useLocation();
  const navigate = useNavigate();
  const [restaurants, setRestaurants] = useState([]);
  const [selected, setSelected] = useState(null);
  const [menu, setMenu] = useState([]);
  const [cart, setCart] = useState([]);
  const [savedOrders, setSavedOrders] = useState(storedOrders);
  const [trackingToken, setTrackingToken] = useState(() => storedOrders()[0]?.token || "");
  const { requested: requestedView, view, needsRestaurant } =
    getPublicView(location.pathname, location.search, Boolean(selected));
  const [chatOpen, setChatOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const selectedRef = useRef(null);

  useEffect(() => {
    setChatOpen(requestedView === "chat");
  }, [requestedView]);

  const setView = (nextView) => {
    navigate(publicViewPath(nextView));
  };
  const navigateFromChat = (nextView) => {
    setChatOpen(false);
    setView(nextView);
  };

  useEffect(() => {
    getPublicRestaurants()
      .then((items) => {
        setRestaurants(items);
        const id = Number(localStorage.getItem("restobot_selected_restaurant"));
        const restaurant = items.find((item) => item.id === id);
        if (restaurant) {
          selectedRef.current = restaurant.id;
          setSelected(restaurant);
          setCart(storedCart(restaurant.id));
          getPublicMenu(restaurant.id).then((products) => {
            if (selectedRef.current !== restaurant.id) return;
            setMenu(products);
            setCart((current) => reconcileCart(current, products));
          }).catch((err) => setError(err.message));
        }
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (selected) localStorage.setItem(`${CART_PREFIX}${selected.id}`, JSON.stringify(cart));
  }, [selected, cart]);

  const rememberOrder = (order, restaurantId) => {
    const record = { token: order.tracking_token, restaurantId, id: order.id };
    setTrackingToken(record.token);
    setSavedOrders((current) => {
      const next = [record, ...current.filter((item) => item.token !== record.token)];
      localStorage.setItem(PUBLIC_STORAGE, JSON.stringify(next));
      return next;
    });
  };

  const openRestaurant = async (restaurant) => {
    selectedRef.current = restaurant.id;
    setSelected(restaurant);
    setCart(storedCart(restaurant.id));
    setTrackingToken(savedOrders.find((item) => item.restaurantId === restaurant.id)?.token || "");
    localStorage.setItem("restobot_selected_restaurant", String(restaurant.id));
    setError("");
    if (requestedView !== "chat") setView("menu");
    setLoading(true);
    try {
      const products = await getPublicMenu(restaurant.id);
      if (selectedRef.current === restaurant.id) {
        setMenu(products);
        setCart((current) => reconcileCart(current, products));
      }
    } catch (err) {
      if (selectedRef.current === restaurant.id) setError(err.message);
    } finally {
      if (selectedRef.current === restaurant.id) setLoading(false);
    }
  };

  const addToCart = (product) => {
    setCart((current) => {
      const found = current.find((item) => item.id === product.id);
      if (found) {
        return current.map((item) =>
          item.id === product.id ? { ...item, quantity: item.quantity + 1 } : item
        );
      }
      return [...current, { ...product, quantity: 1 }];
    });
  };

  const updateQuantity = (productId, quantity) => {
    if (quantity < 1) {
      setCart((current) => current.filter((item) => item.id !== productId));
      return;
    }
    setCart((current) =>
      current.map((item) => item.id === productId ? { ...item, quantity } : item)
    );
  };

  const applyChatCartAction = (action) => {
    if (!action) return;
    const { type, product, quantity } = action;
    setCart((current) => {
      const found = current.find((item) => item.id === product.id);
      if (type === "remove") return current.filter((item) => item.id !== product.id);
      if (type === "set") {
        return current.map((item) => item.id === product.id ? { ...product, quantity } : item);
      }
      if (type === "add") {
        return found
          ? current.map((item) => item.id === product.id ? { ...product, quantity: item.quantity + quantity } : item)
          : [...current, { ...product, quantity }];
      }
      return current;
    });
  };

  const total = useMemo(
    () => cart.reduce((sum, item) => sum + item.price * item.quantity, 0),
    [cart]
  );

  return (
    <main className="public-experience">
      <PublicHeader cartCount={selected ? cart.reduce((sum, item) => sum + item.quantity, 0) : null} />
      {error && <div className="public-error">{error}</div>}
      {view === "restaurants" && (
        <RestaurantDirectory
          restaurants={restaurants}
          loading={loading}
          hasError={Boolean(error) && restaurants.length === 0}
          prompt={needsRestaurant && !selected}
          onSelect={openRestaurant}
        />
      )}
      {view === "menu" && selected && (
        <RestaurantMenu key={`menu-${selected.id}`}
          restaurant={selected}
          menu={menu}
          loading={loading}
          hasError={Boolean(error)}
          cartCount={cart.reduce((sum, item) => sum + item.quantity, 0)}
          onAdd={addToCart}
          onCart={() => setView("cart")}
          onBack={() => setView("restaurants")}
        />
      )}
      {view === "cart" && selected && (
        <CartPage
          restaurant={selected}
          cart={cart}
          total={total}
          onQuantity={updateQuantity}
          onBack={() => setView("menu")}
          onOrderCreated={(order) => rememberOrder(order, selected.id)}
          onPaymentApproved={() => {
            localStorage.removeItem(`restobot_pending_${selected.id}`);
            setCart([]);
          }}
          onPaymentComplete={() => setView("tracking")}
        />
      )}
      {view === "tracking" && <OrderTrackingPage trackingToken={trackingToken} savedOrders={savedOrders}
        onPaymentComplete={(restaurantId) => {
          localStorage.removeItem(`restobot_pending_${restaurantId}`);
          localStorage.removeItem(`${CART_PREFIX}${restaurantId}`);
          if (selectedRef.current === restaurantId) setCart([]);
        }}
        onOrderLookup={(token, order) => {
          setTrackingToken(token);
          if (order?.restaurant_id) rememberOrder({ tracking_token: token, id: order.id }, order.restaurant_id);
        }} />}

      {selected && (
        <div hidden={view === "restaurants"}>
          <ChatWidget key={`chat-${selected.id}`} restaurant={selected} cart={cart}
            showIntroduction={view === "menu"}
            open={chatOpen} setOpen={(open) => {
              setChatOpen(open);
              if (!open && requestedView === "chat") setView("menu");
            }}
            trackingToken={trackingToken} onCartAction={applyChatCartAction}
            onMenu={() => navigateFromChat("menu")} onCart={() => navigateFromChat("cart")}
            onTracking={() => navigateFromChat("tracking")} />
        </div>
      )}
    </main>
  );
}

function RestaurantDirectory({ restaurants, loading, hasError, prompt, onSelect }) {
  const [search, setSearch] = useState("");
  const [businessType, setBusinessType] = useState("");
  const types = [...new Set(restaurants.map((item) => item.business_type).filter(Boolean))].sort((a, b) => a.localeCompare(b));
  const normalizedSearch = search.trim().toLocaleLowerCase();
  const visibleRestaurants = restaurants.filter((restaurant) => {
    const matchesSearch = !normalizedSearch || [restaurant.name, restaurant.description, restaurant.business_type]
      .some((value) => String(value || "").toLocaleLowerCase().includes(normalizedSearch));
    return matchesSearch && (!businessType || restaurant.business_type === businessType);
  });
  return (
    <section className="public-directory">
      <div className="public-hero">
        <div className="eyebrow">{t("RESTAURANTES CERCA DE TI")}</div>
        <h1>{t("Encuentra tu próximo")} <span>{t("plato favorito.")}</span></h1>
        <p>{t("Explora menús reales y realiza tu pedido sin salir de la plataforma.")}</p>
        {prompt && <p role="status">{t("Selecciona un restaurante para continuar.")}</p>}
      </div>
      {loading ? (
        <div className="public-loading">{t("Cargando restaurantes...")}</div>
      ) : hasError ? null : restaurants.length === 0 ? (
        <div className="public-empty">
          <span>⌕</span>
          <h2>{t("No hay restaurantes disponibles")}</h2>
          <p>{t("Vuelve pronto para descubrir nuevos espacios.")}</p>
        </div>
      ) : (
        <>
        <div className="catalog-toolbar" role="search">
          <label className="catalog-search"><span aria-hidden="true">⌕</span><input type="search" value={search}
            onChange={(event) => setSearch(event.target.value)} placeholder={t("Buscar restaurantes por nombre o tipo...")}
            aria-label={t("Buscar restaurantes")} /></label>
          <label className="catalog-select-label"><span>{t("Tipo de restaurante")}</span>
            <select value={businessType} onChange={(event) => setBusinessType(event.target.value)}>
              <option value="">{t("Todos los tipos")}</option>
              {types.map((type) => <option key={type} value={type}>{type}</option>)}
            </select>
          </label>
        </div>
        {visibleRestaurants.length === 0 ? <div className="public-empty catalog-no-results"><h2>{t("No encontramos restaurantes")}</h2><p>{t("Prueba con otro nombre o cambia los filtros.")}</p></div> : <div className="restaurant-grid">
          {visibleRestaurants.map((restaurant) => (
            <article className="restaurant-card" key={restaurant.id}>
              <div className="restaurant-card-cover">
                {restaurant.logo_url ? (
                  <><img src={restaurant.logo_url} alt={t("Logo de {name}").replace("{name}", restaurant.name)} onError={(event) => { event.currentTarget.hidden = true; event.currentTarget.nextElementSibling?.removeAttribute("hidden"); }} />
                  <span className="image-fallback" hidden>✦</span></>
                ) : (
                  <span aria-label={t("Logo predeterminado")}>✦</span>
                )}
              </div>
              <div className="restaurant-card-body">
                <div className="restaurant-card-title-row"><h2>{restaurant.name}</h2><span className="restaurant-open-label">{t("Disponible")}</span></div>
                <small>{restaurant.business_type}</small>
                <p>{restaurant.description || t("Consulta el menú y realiza tu pedido.")}</p>
                <button className="restaurant-card-link" type="button" onClick={() => onSelect(restaurant)}>
                  {t("Ver menú")} <span aria-hidden="true">→</span>
                </button>
              </div>
            </article>
          ))}
        </div>}
        </>
      )}
    </section>
  );
}

function RestaurantMenu({ restaurant, menu, loading, hasError, cartCount, onAdd, onCart, onBack }) {
  const [category, setCategory] = useState("");
  const [search, setSearch] = useState("");
  const [selectedProduct, setSelectedProduct] = useState(null);

  useEffect(() => {
    if (!selectedProduct) return undefined;
    const closeOnEscape = (event) => {
      if (event.key === "Escape") setSelectedProduct(null);
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [selectedProduct]);
  const categories = [...new Set(menu.map((product) => product.category).filter(Boolean))].sort();
  const normalizedSearch = search.trim().toLocaleLowerCase();
  const visible = menu.filter((product) => (!category || product.category === category) &&
    (!normalizedSearch || [product.name, product.description, product.category]
      .some((value) => String(value || "").toLocaleLowerCase().includes(normalizedSearch))));
  return (
    <section className="public-menu">
      <button className="public-back" onClick={onBack}>
        {t("← Todos los restaurantes")}
      </button>
      <div className="public-menu-heading">
        <div className="public-menu-brand">
          {restaurant.logo_url ? (
            <><img className="restaurant-menu-logo" src={restaurant.logo_url} alt={t("Logo de {name}").replace("{name}", restaurant.name)} onError={(event) => { event.currentTarget.hidden = true; event.currentTarget.nextElementSibling?.removeAttribute("hidden"); }} />
            <div className="restaurant-menu-logo default" hidden>✦</div></>
          ) : (
            <div className="restaurant-menu-logo default">✦</div>
          )}
          <div className="public-menu-intro">
            <h1>{restaurant.name}</h1>
            <small>{restaurant.business_type}</small>
            <p>{restaurant.description || t("Menu disponible para pedidos.")}</p>
          </div>
        </div>
        {cartCount > 0 && (
          <button className="primary-button" onClick={onCart}>
            {t("Ver carrito")} · {cartCount}
          </button>
        )}
      </div>
      {loading ? (
        <div className="public-loading">{t("Cargando menú...")}</div>
      ) : hasError ? null : menu.length === 0 ? (
        <div className="public-empty">
          <h2>{t("El menú aún no tiene productos disponibles")}</h2>
        </div>
      ) : (
        <>
        <div className="catalog-toolbar product-catalog-toolbar" role="search">
          <label className="catalog-search"><span aria-hidden="true">⌕</span><input type="search" value={search}
            onChange={(event) => setSearch(event.target.value)} placeholder={t("Buscar productos por nombre o descripción...")}
            aria-label={t("Buscar productos")} /></label>
        </div>
        {categories.length > 0 && <div className="category-filters" aria-label={t("Categorías")}>
          <button className={!category ? "active" : ""} aria-pressed={!category} onClick={() => setCategory("")}>{t("Todos")}</button>
          {categories.map((name) => <button key={name} className={category === name ? "active" : ""}
            aria-pressed={category === name}
            onClick={() => setCategory(name)}>{name}</button>)}
        </div>}
        {visible.length === 0 ? <div className="public-empty catalog-no-results"><h2>{t("No encontramos productos")}</h2><p>{t("Prueba con otro término o selecciona otra categoría.")}</p></div> : <div className="product-grid">
          {visible.map((product) => (
            <article className="product-card" key={product.id}>
              <div className="product-card-icon">
                {product.image_url ? (
                  <><img src={product.image_url} alt={product.name} onError={(event) => { event.currentTarget.hidden = true; event.currentTarget.nextElementSibling?.removeAttribute("hidden"); }} />
                  <span className="image-fallback" hidden>✦</span></>
                ) : (
                  <span>✦</span>
                )}
              </div>
              <div className="product-card-body">
                <div className="product-card-title-row"><h2>{product.name}</h2><span className="product-available-dot" aria-label={t("Disponible")} /></div>
                {product.category && <small className="product-category">{product.category}</small>}
                <p>{product.description || t("Disponible para pedir.")}</p>
                <button className="product-details-trigger" type="button"
                  onClick={() => setSelectedProduct(product)}>{t("Ver detalles")} <span aria-hidden="true">↗</span></button>
              </div>
              <footer>
                <strong>{money(product.price)}</strong>
                <button type="button" aria-label={t("Agregar {name} al carrito").replace("{name}", product.name)}
                  onClick={() => onAdd(product)}>{t("Agregar")} <span aria-hidden="true">+</span></button>
              </footer>
            </article>
          ))}
        </div>}
        </>
      )}
      {selectedProduct && (
        <div className="product-detail-backdrop" role="presentation" onMouseDown={(event) => {
          if (event.target === event.currentTarget) setSelectedProduct(null);
        }}>
          <section className="product-detail-dialog" role="dialog" aria-modal="true"
            aria-labelledby="product-detail-title" aria-describedby="product-detail-description">
            <button className="product-detail-close" type="button" aria-label={t("Cerrar detalles")}
              onClick={() => setSelectedProduct(null)}>×</button>
            <div className="product-detail-visual">
              {selectedProduct.image_url ? (
                <img src={selectedProduct.image_url} alt={selectedProduct.name}
                  onError={(event) => { event.currentTarget.hidden = true; event.currentTarget.nextElementSibling?.removeAttribute("hidden"); }} />
              ) : null}
              <span className="product-detail-fallback" hidden={Boolean(selectedProduct.image_url)}>✦</span>
            </div>
            <div className="product-detail-content">
              <div className="product-detail-eyebrow">
                <span>{selectedProduct.category || t("Especialidad de la casa")}</span>
                <span className="product-detail-status"><i />{t("Disponible")}</span>
              </div>
              <h2 id="product-detail-title">{selectedProduct.name}</h2>
              <p id="product-detail-description" className="product-detail-description">
                {selectedProduct.description || t("Un producto preparado para disfrutar. Consulta con el restaurante si necesitas información adicional.")}
              </p>
              <div className="product-detail-bottom">
                <div><small>{t("Precio")}</small><strong>{money(selectedProduct.price)}</strong></div>
                <button type="button" onClick={() => {
                  onAdd(selectedProduct);
                  setSelectedProduct(null);
                }}>{t("Agregar al carrito")} <span aria-hidden="true">＋</span></button>
              </div>
            </div>
          </section>
        </div>
      )}
    </section>
  );
}

function CartPage({ restaurant, cart, total, onQuantity, onBack, onOrderCreated, onPaymentApproved, onPaymentComplete }) {
  const [form, setForm] = useState({ customer_phone: "", delivery_address: "", notes: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [created, setCreated] = useState(null);

  const submit = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const key = `restobot_pending_${restaurant.id}`;
      if (cart.some((item) => item.unavailable)) {
        throw new Error(t("Retira los productos que ya no están disponibles antes de continuar."));
      }
      const token = localStorage.getItem(key) || newToken();
      localStorage.setItem(key, token);
      const order = await createPublicOrder({
        tracking_token: token,
        restaurant_id: restaurant.id,
        customer_phone: form.customer_phone.trim(),
        delivery_address: form.delivery_address.trim(),
        notes: form.notes.trim() || null,
        items: cart.map((item) => ({ product_id: item.id, quantity: item.quantity })),
      });
      onOrderCreated(order);
      setCreated(order);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  if (created) {
    return (
      <SimulatedPayment
        order={created}
        total={created.total}
        cart={created.items}
        restaurant={restaurant}
        onApproved={onPaymentApproved}
        onComplete={onPaymentComplete}
      />
    );
  }

  if (cart.length === 0) {
    return (
      <section className="public-empty">
        <h2>{t("Tu carrito está vacío")}</h2>
        <button className="primary-button" onClick={onBack}>{t("Volver al menú")}</button>
      </section>
    );
  }

  return (
    <section className="cart-layout">
      <div className="cart-items">
        <button className="public-back" onClick={onBack}>{t("← Volver al menú")}</button>
        <h1>{t("Tu pedido")}</h1>
        <p className="cart-restaurant">{t("De")} {restaurant.name}</p>
        {cart.map((item) => (
          <article className="cart-item" key={item.id}>
            <div className="cart-item-photo">
              {item.image_url ? <img src={item.image_url} alt={item.name}
                onError={(event) => { event.currentTarget.hidden = true; event.currentTarget.nextElementSibling?.removeAttribute("hidden"); }} /> : null}
              <span className="image-fallback" hidden={Boolean(item.image_url)}>✦</span>
            </div>
            <div className="cart-item-details">
              <h2>{item.name}</h2>
              <span>{money(item.price)} {t("c/u")}</span>
              {item.unavailable && <p className="public-error-inline">{t("Ya no está disponible. Retíralo del carrito.")}</p>}
            </div>
            <div className="quantity-control">
              <button type="button" onClick={() => onQuantity(item.id, item.quantity - 1)}>−</button>
              <strong>{item.quantity}</strong>
              <button type="button" onClick={() => onQuantity(item.id, item.quantity + 1)}>+</button>
            </div>
            <strong>{money(item.price * item.quantity)}</strong>
          </article>
        ))}
      </div>
      <form className="checkout-card" onSubmit={submit}>
        <h2>{t("Datos de entrega")}</h2>
        {error && <p className="public-error-inline">{error}</p>}
        <label>
          {t("Teléfono")}
          <input
            type="tel"
            value={form.customer_phone}
            onChange={(event) => setForm({ ...form, customer_phone: event.target.value })}
            placeholder="+57 300 000 0000"
            required
          />
        </label>
        <label>
          {t("Dirección")}
          <input
            value={form.delivery_address}
            onChange={(event) => setForm({ ...form, delivery_address: event.target.value })}
            placeholder={t("Dirección de entrega")}
            required
          />
        </label>
        <label>
          {t("Notas")}
          <textarea
            value={form.notes}
            onChange={(event) => setForm({ ...form, notes: event.target.value })}
            placeholder={t("Instrucciones opcionales")}
          />
        </label>
        <div className="cart-total">
          <span>Total</span>
          <strong>{money(total)}</strong>
        </div>
        <button className="primary-button" disabled={loading}>
          {t(loading ? "Creando pedido..." : "Confirmar pedido")}
        </button>
      </form>
    </section>
  );
}

function SimulatedPayment({ order, total, cart, restaurant, onApproved, onComplete }) {
  const [method, setMethod] = useState("Tarjeta demostrativa");
  const [processing, setProcessing] = useState(false);
  const [result, setResult] = useState(null);

  const pay = async (approved) => {
    setProcessing(true);
    setResult(null);
    await new Promise((resolve) => window.setTimeout(resolve, 900));
    try {
      const response = await simulatePayment(order.tracking_token, {
        method,
        approve: approved,
      });
      setResult(response);
      if (response.approved) onApproved();
    } catch (error) {
      setResult({ error: error.message });
    } finally {
      setProcessing(false);
    }
  };

  if (result?.approved) {
    return (
      <section className="order-result payment-result">
        <span className="success-mark">✓</span>
        <div className="eyebrow">{t("PAGO APROBADO · DEMOSTRACIÓN")}</div>
        <h1>{t("¡Pago simulado aprobado!")}</h1>
        <p>{t("El pedido fue confirmado y comenzará su recorrido automático.")}</p>
        <p>{t("Tu identificador de seguimiento se guardó en este navegador.")}</p>
        <button className="primary-button" onClick={onComplete}>
          {t("Consultar seguimiento")}
        </button>
      </section>
    );
  }

  if (result && result.error) {
    return (
      <section className="order-result payment-result">
        <div className="eyebrow">{t("RESULTADO DEL PAGO")}</div>
        <h1>{t("No se pudo completar")}</h1>
        <p className="public-error-inline">{result.error}</p>
        <button className="primary-button" onClick={() => setResult(null)}>{t("Intentar nuevamente")}</button>
      </section>
    );
  }

  if (result?.approved === false) {
    return (
      <section className="order-result payment-result">
        <span className="payment-rejected">×</span>
        <div className="eyebrow">{t("PAGO RECHAZADO · DEMOSTRACIÓN")}</div>
        <h1>{t("El pago fue rechazado")}</h1>
        <p>{t("Ninguna cuenta financiera fue utilizada ni se almacenaron datos bancarios.")}</p>
        <button className="primary-button" onClick={() => setResult(null)}>
          {t("Intentar nuevamente")}
        </button>
      </section>
    );
  }

  return (
    <section className="payment-layout">
      <div className="payment-card">
        <div className="eyebrow">{t("PASARELA DE DEMOSTRACIÓN")}</div>
        <h1>{t("Completa el pago simulado")}</h1>
        <p>{t("Esta experiencia no procesa dinero real ni solicita datos financieros.")}</p>
        <div className="payment-methods">
          {["Tarjeta demostrativa", "Billetera de prueba", "Efectivo contra entrega"].map((item) => (
            <button
              type="button"
              className={method === item ? "active" : ""}
              onClick={() => setMethod(item)}
              key={item}
            >
              {t(item)}
            </button>
          ))}
        </div>
        <div className="payment-actions">
          <button className="primary-button" disabled={processing} onClick={() => pay(true)}>
            {t(processing ? "Procesando..." : "Simular pago aprobado")}
          </button>
          <button className="secondary-button" disabled={processing} onClick={() => pay(false)}>
            {t("Simular rechazo")}
          </button>
        </div>
      </div>
      <aside className="payment-summary">
        <span className="eyebrow">{t("RESUMEN")}</span>
        <h2>{restaurant.name}</h2>
        {cart.map((item, index) => (
          <div key={`${item.product_id}-${index}`}>
            <span>{item.quantity} × {item.product_name || t("Producto")}</span>
            {item.unit_price != null && <strong>{money(item.unit_price * item.quantity)}</strong>}
          </div>
        ))}
        <footer>
          <span>Total</span>
          <strong>{money(total)}</strong>
        </footer>
      </aside>
    </section>
  );
}

function OrderTrackingPage({ trackingToken, savedOrders, onOrderLookup, onPaymentComplete }) {
  const [token, setToken] = useState(trackingToken);
  const [order, setOrder] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [confirming, setConfirming] = useState(false);
  const [confirmationMessage, setConfirmationMessage] = useState("");

  useEffect(() => {
    if (!trackingToken || trackingToken.length < 32) return undefined;
    let active = true;
    const refresh = async () => {
      try {
        const nextOrder = await trackPublicOrder(trackingToken);
        const nextNotifications = await getOrderNotifications(trackingToken);
        if (active) {
          if (nextOrder.payment_status === "approved" &&
              localStorage.getItem(`restobot_pending_${nextOrder.restaurant_id}`) === trackingToken) {
            onPaymentComplete(nextOrder.restaurant_id);
          }
          setOrder(nextOrder);
          setNotifications(nextNotifications);
          setError("");
        }
      } catch (err) {
        if (active) setError(`${t("No se pudo actualizar el seguimiento:")} ${err.message}`);
      }
    };
    setToken(trackingToken);
    setOrder(null);
    setNotifications([]);
    refresh();
    const interval = window.setInterval(refresh, 5000);
    return () => { active = false; window.clearInterval(interval); };
  }, [trackingToken]);

  const lookup = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const nextOrder = await trackPublicOrder(token.trim());
      onOrderLookup(token.trim(), nextOrder);
      setOrder(nextOrder);
      setNotifications(await getOrderNotifications(token.trim()));
    } catch (err) {
      setOrder(null);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const steps = [
    ["pendiente", "Recibido"],
    ["aceptado", "Confirmado"],
    ["en_preparacion", "En preparación"],
    ["listo_despacho", "Listo"],
    ["en_camino", "En camino"],
    ["entregado", "Entregado"],
  ];
  const currentIndex = order ? steps.findIndex(([status]) => status === (order.status === "recibido" ? "pendiente" : order.status)) : -1;

  return (
    <section className="tracking-page">
      <div className="tracking-card">
        <div className="eyebrow">{t("SEGUIMIENTO SEGURO")}</div>
        <h1>{t("Consulta tu pedido")}</h1>
        <p>{t("Tu seguimiento se conserva en este navegador. También puedes ingresar un identificador privado.")}</p>
        {savedOrders.length > 0 && (
          <label className="saved-order-select">{t("Tus pedidos")}
            <select value={trackingToken} onChange={(event) => onOrderLookup(event.target.value)}>
              <option value="">{t("Selecciona un pedido")}</option>
              {savedOrders.map((item) => <option value={item.token} key={item.token}>{t("Pedido")} #{item.id}</option>)}
            </select>
          </label>
        )}
        {trackingToken && <button className="public-back token-copy" type="button" onClick={async () => {
          try {
            await navigator.clipboard.writeText(trackingToken);
            setConfirmationMessage(t("Identificador copiado. Guárdalo de forma privada."));
          } catch {
            setError(t("No se pudo copiar el identificador. Comprueba los permisos del navegador."));
          }
        }}>{t("Copiar identificador privado")}</button>}
        {confirmationMessage && !order && <p className="tracking-confirmation">{confirmationMessage}</p>}
        <form onSubmit={lookup}>
          <input
            type="password"
            value={token}
            onChange={(event) => setToken(event.target.value)}
            placeholder={t("Identificador del pedido")}
            minLength={32}
            required
          />
          <button className="primary-button" disabled={loading}>
            {t(loading ? "Consultando..." : "Consultar")}
          </button>
        </form>
        {error && <p className="public-error-inline">{error}</p>}
        {order && (
          <div className="tracking-result">
            <div className="tracking-result-heading">
              <div>
                <small>{order.restaurant_name}</small>
                <h2>{t("Pedido")} #{order.id}</h2>
              </div>
              <strong>{money(order.total)}</strong>
            </div>
              {order.payment_status !== "approved" && order.status === "pendiente" && (
                <div className="tracking-payment">
                  <p>{t("Este pedido aún espera el pago simulado.")}</p>
                  <button className="primary-button" disabled={confirming} onClick={async () => {
                    setConfirming(true);
                    try {
                      await simulatePayment(trackingToken, { method: "Pago de demostración", approve: true });
                      onPaymentComplete(order.restaurant_id);
                      setOrder(await trackPublicOrder(trackingToken));
                      setNotifications(await getOrderNotifications(trackingToken));
                      setError("");
                    } catch (err) {
                      setError(err.message);
                    } finally {
                      setConfirming(false);
                    }
                  }}>{t("Confirmar pago simulado")}</button>
                </div>
              )}
            {order.status === "cancelado" ? (
              <div className="tracking-cancelled">{t("Pedido cancelado")}</div>
            ) : (
              <div className="tracking-steps">
                {steps.map(([status, label], index) => (
                  <div className={index === currentIndex ? "active current" : index < currentIndex ? "active" : ""} key={status}>
                    <span>{index <= currentIndex ? "✓" : index + 1}</span>
                    <b>{t(label)}</b>
                  </div>
                ))}
              </div>
            )}
            <div className="tracking-items">
              {order.items.map((item) => (
                <div key={item.product_name}>
                  <span>{item.quantity} × {item.product_name}</span>
                  {item.unit_price != null && <strong>{money(item.unit_price * item.quantity)}</strong>}
                </div>
              ))}
            </div>
            {order.status === "entregado" && !order.customer_confirmed && (
              <button
                className="primary-button delivery-confirm"
                disabled={confirming}
                onClick={async () => {
                  setConfirming(true);
                  setConfirmationMessage("");
                  try {
                    const result = await confirmDelivery(token.trim());
                    setConfirmationMessage(
                      t(result.already_confirmed
                        ? "La recepción ya estaba confirmada."
                        : "Recepción confirmada. ¡Gracias por tu compra!"),
                    );
                    setOrder(await trackPublicOrder(token.trim()));
                  } catch (err) {
                    setConfirmationMessage(err.message);
                  } finally {
                    setConfirming(false);
                  }
                }}
              >
                {t(confirming ? "Confirmando..." : "Confirmar que recibí mi pedido")}
              </button>
            )}
            {order.customer_confirmed && (
              <div className="delivery-confirmed">{t("✓ Recepción confirmada por el cliente")}</div>
            )}
            {confirmationMessage && (
              <p className="tracking-confirmation">{confirmationMessage}</p>
            )}
            <SimulatedMap status={order.status} />
            <div className="order-notifications">
              <h3>{t("Notificaciones")}</h3>
              {notifications.length === 0 ? (
                <p>{t("Aún no hay novedades.")}</p>
              ) : notifications.map((notification) => (
                <article key={notification.id}>
                  <strong>{notification.title}</strong>
                  <p>{notification.message}</p>
                </article>
              ))}
            </div>
          </div>
        )}
      </div>
    </section>
  );
}

function SimulatedMap({ status }) {
  const progress =
    status === "listo_despacho" ? 18 :
    status === "en_camino" ? 62 :
    status === "entregado" ? 100 : 8;
  return (
    <section className="simulation-map" aria-label={t("Mapa simulado de seguimiento")}>
      <header>
        <div>
          <span className="eyebrow">{t("SIMULACIÓN DE RECORRIDO")}</span>
          <h3>{t("Ubicación del domicilio")}</h3>
        </div>
        <b>{t(status === "entregado" ? "Destino alcanzado" : "Trayecto demostrativo")}</b>
      </header>
      <div className="map-canvas">
        <span className="map-road road-one" />
        <span className="map-road road-two" />
        <div className="map-marker restaurant-marker">⌂<small>{t("Restaurante")}</small></div>
        <div
          className={`map-marker courier-marker ${status === "en_camino" ? "moving" : ""}`}
          style={{ left: `${progress}%` }}
        >
          ◉<small>{t("Domiciliario")}</small>
        </div>
        <div className="map-marker destination-marker">⚑<small>{t("Destino")}</small></div>
      </div>
      <p>{t("Las ubicaciones son ficticias y no representan GPS ni seguimiento real.")}</p>
    </section>
  );
}

function ChatWidget({ restaurant, cart, trackingToken, onCartAction, onMenu, onCart, onTracking, open, setOpen, showIntroduction }) {
  const [introDismissed, setIntroDismissed] = useState(
    () => localStorage.getItem(ASSISTANT_INTRO_KEY) === "1"
  );
  const [message, setMessage] = useState("");
  const [sessionId, setSessionId] = useState(() => localStorage.getItem(`restobot_chat_${restaurant.id}`) || "");
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      greeting: true,
    },
  ]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [humanMode, setHumanMode] = useState(false);
  const inFlight = useRef(false);
  const controller = useRef(null);
  const mounted = useRef(true);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      controller.current?.abort();
    };
  }, []);

  useEffect(() => {
    if (!open) controller.current?.abort();
  }, [open]);

  // Keep the newest message visible when the chat opens, history loads,
  // a response streams in, or the customer sends another message.
  useEffect(() => {
    if (!open) return undefined;
    const frame = window.requestAnimationFrame(() => {
      messagesEndRef.current?.scrollIntoView({ block: "end", behavior: "auto" });
    });
    return () => window.cancelAnimationFrame(frame);
  }, [open, messages, loading, error, humanMode]);

  useEffect(() => {
    if (!open || !sessionId) return;
    let active = true;
    getPublicConversation(sessionId).then((conversation) => {
      if (!active) return;
      setHumanMode(Boolean(conversation.needs_human));
      if (conversation.messages?.length) setMessages(conversation.messages);
    }).catch(() => {});
    return () => { active = false; };
  }, [open, sessionId]);

  useEffect(() => {
    if (!open || !humanMode || !sessionId) return undefined;
    let active = true;
    const refresh = () => getPublicConversation(sessionId).then((conversation) => {
      if (!active) return;
      setMessages(conversation.messages || []);
      if (!conversation.needs_human) setHumanMode(false);
    }).catch(() => {});
    refresh();
    const interval = window.setInterval(refresh, 1800);
    return () => { active = false; window.clearInterval(interval); };
  }, [open, humanMode, sessionId]);

  const dismissIntro = () => {
    localStorage.setItem(ASSISTANT_INTRO_KEY, "1");
    setIntroDismissed(true);
  };

  const sendMessage = async (text, productId = null) => {
    text = text.trim();
    if (!text || loading || inFlight.current) return;
    inFlight.current = true;
    setMessage("");
    setLoading(true);
    setError("");
    if (humanMode) {
      try {
        await sendPublicHumanMessage(sessionId, text);
        const conversation = await getPublicConversation(sessionId);
        if (mounted.current) setMessages(conversation.messages || []);
      } catch (err) {
        if (mounted.current) setError(err.message);
      } finally {
        inFlight.current = false;
        if (mounted.current) setLoading(false);
      }
      return;
    }
    controller.current = new AbortController();
    setMessages((current) => [...current, { role: "user", content: text }, { role: "assistant", content: "" }]);
    try {
      const response = await streamPublicChatMessage({
        restaurantId: restaurant.id,
        message: text,
        sessionId,
        cart,
        trackingToken,
        productId,
        signal: controller.current.signal,
        onChunk: (chunk) => {
          if (!mounted.current) return;
          setMessages((current) => current.map((item, index) =>
            index === current.length - 1 ? { ...item, content: item.content + chunk } : item
          ));
        },
      });
      if (mounted.current) {
        setSessionId(response.session_id);
        localStorage.setItem(`restobot_chat_${restaurant.id}`, response.session_id);
        onCartAction(response.cart_action);
        if (response.needs_human) {
          setHumanMode(true);
          getPublicConversation(response.session_id).then((conversation) => {
            if (mounted.current) setMessages(conversation.messages || []);
          }).catch(() => {});
        }
        setMessages((current) => current.map((item, index) =>
          index === current.length - 1
            ? { ...item, products: response.products || [], actions: response.actions || [] }
            : item
        ));
      }
    } catch (err) {
      if (mounted.current) {
        setMessages((current) => current.slice(0, -1));
        if (err.message === "Sesión de conversación no disponible") {
          localStorage.removeItem(`restobot_chat_${restaurant.id}`);
          setSessionId("");
        }
        setError(err.name === "AbortError" ? t("La respuesta fue cancelada.") : err.message);
      }
    } finally {
      inFlight.current = false;
      controller.current = null;
      if (mounted.current) setLoading(false);
    }
  };

  const toggleChat = () => {
    if (open) controller.current?.abort();
    setOpen(!open);
  };

  return (
    <>
      {showIntroduction && !introDismissed && !open && (
        <aside className="chat-intro" aria-labelledby="chat-intro-title">
          <button type="button" className="chat-intro-close" onClick={dismissIntro}
            aria-label={t("Cerrar presentación del asistente")}>×</button>
          <h2 id="chat-intro-title">{t("¿Conoces nuestro asistente virtual?")}</h2>
          <p>{t("Soy tu asistente virtual de RestoBot IA. Puedo ayudarte a descubrir restaurantes, consultar productos, resolver dudas y obtener información sobre tus pedidos.")}</p>
          <button type="button" className="chat-intro-action" onClick={() => { dismissIntro(); setOpen(true); }}>
            {t("Toca aquí para conversar conmigo.")}
          </button>
        </aside>
      )}
      {open && (
        <section className="chat-panel" aria-label={t("Chat con {name}").replace("{name}", restaurant.name)}>
          <header>
            <div>
              <span className="chat-avatar">✦</span>
              <div>
                <strong>{humanMode ? t("Atención del restaurante") : t("Asistente de {name}").replace("{name}", restaurant.name)}</strong>
                <small>{humanMode ? t("Un empleado puede responderte aquí") : t("Asistente del restaurante")}</small>
              </div>
            </div>
            <button aria-label={t("Cerrar chat")} onClick={toggleChat}>×</button>
          </header>
          {humanMode && <div className="chat-human-notice" role="status">{t("Estás conectado con el equipo del restaurante. El asistente automático está pausado mientras te atienden.")}</div>}
          <div className="chat-messages" aria-live="polite" aria-relevant="additions text">
            {messages.filter((item) => item.content || item.greeting).map((item, index) => (
              <div className={`chat-message ${item.role === "staff" ? "assistant staff" : item.role}`} key={item.id || `${item.role}-${index}`}>
                {item.role === "staff" && <small className="chat-sender-name">{item.sender_name || t("Personal del restaurante")}</small>}
                {item.role === "system" && <small className="chat-sender-name">{t("Sistema")}</small>}
                <span>{item.greeting ? t("¡Hola! Soy el asistente de {name}. ¿Qué te gustaría saber?").replace("{name}", restaurant.name) : item.content}</span>
                {item.products?.length > 0 && (
                  <div className="chat-products">
                    {item.products.map((product) => (
                      <div className="chat-product" key={product.id}>
                        {product.image_url && <img src={product.image_url} alt="" onError={(event) => { event.currentTarget.hidden = true; }} />}
                        <div><strong>{product.name}</strong><small>{money(product.price)} · {t(product.available ? "Disponible" : "No disponible")}</small></div>
                        {product.available && <button type="button" disabled={loading}
                          onClick={() => sendMessage(`Agregar ${product.name}`, product.id)}>{t("Agregar")}</button>}
                      </div>
                    ))}
                  </div>
                )}
                {item.actions?.length > 0 && (
                  <div className="chat-actions">
                    {item.actions.includes("menu") && <button type="button" onClick={onMenu}>{t("Ver menú")}</button>}
                    {item.actions.includes("cart") && <button type="button" onClick={onCart}>{t("Ver carrito")}</button>}
                    {item.actions.includes("tracking") && <button type="button" onClick={onTracking}>{t("Seguir pedido")}</button>}
                  </div>
                )}
              </div>
            ))}
            {loading && <div className="chat-message assistant" role="status">{t("Escribiendo...")}</div>}
            {error && <div className="chat-error">{error}</div>}
            <div ref={messagesEndRef} className="chat-messages-end" aria-hidden="true" />
          </div>
          {!humanMode && <button type="button" className="chat-human-request" disabled={loading}
            onClick={() => sendMessage("Quiero hablar con una persona del restaurante.")}>{t("Solicitar ayuda de una persona")}</button>}
          <form onSubmit={(event) => { event.preventDefault(); sendMessage(message); }}>
            <input
              value={message}
              onChange={(event) => setMessage(event.target.value)}
              placeholder={t(humanMode ? "Escribe un mensaje para el restaurante..." : "Escribe tu pregunta...")}
              maxLength={2000}
            />
            <button aria-label={t("Enviar")} disabled={loading}>→</button>
          </form>
        </section>
      )}
      <button className="chat-fab" onClick={toggleChat} aria-label={t(open ? "Cerrar asistente" : "Abrir asistente")}>
        {open ? "×" : "✦"}
      </button>
    </>
  );
}
