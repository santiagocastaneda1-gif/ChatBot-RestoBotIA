import { useEffect, useMemo, useRef, useState } from "react";
import {
  createPublicOrder,
  getPublicMenu,
  getPublicRestaurants,
  streamPublicChatMessage,
  trackPublicOrder,
  simulatePayment,
  confirmDelivery,
  getOrderNotifications,
} from "../api.js";
import PreferenceControls from "../components/PreferenceControls.jsx";
import { t, usePreferences } from "../preferences.js";

const money = (value) => `$${Number(value || 0).toFixed(2)}`;

export default function PublicExperiencePage() {
  usePreferences();
  const [restaurants, setRestaurants] = useState([]);
  const [selected, setSelected] = useState(null);
  const [menu, setMenu] = useState([]);
  const [cart, setCart] = useState([]);
  const [trackingToken, setTrackingToken] = useState("");
  const [view, setView] = useState(
    window.location.pathname.startsWith("/pedido") ? "tracking" : "restaurants"
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    getPublicRestaurants()
      .then(setRestaurants)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const openRestaurant = async (restaurant) => {
    setSelected(restaurant);
    setCart([]);
    setTrackingToken("");
    setError("");
    setView("menu");
    setLoading(true);
    try {
      setMenu(await getPublicMenu(restaurant.id));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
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
      <header className="public-nav">
        <button className="brand-lockup" onClick={() => window.location.assign("/")}>
          <span className="brand-symbol">✦</span>
          <span><strong>RestoBot</strong> <em>AI</em></span>
        </button>
        <nav>
          <button onClick={() => window.location.assign("/")}>Inicio</button>
          <button onClick={() => setView("restaurants")}>Restaurantes</button>
          {cart.length > 0 && <button onClick={() => setView("cart")}>Carrito ({cart.length})</button>}
          <button onClick={() => setView("tracking")}>Seguir pedido</button>
        </nav>
        <button className="public-admin-link" onClick={() => window.location.assign("/login")}>
          Soy restaurante
        </button>
        <PreferenceControls compact />
      </header>
      {cart.length > 0 && view !== "cart" && (
        <button className="public-cart-fab" onClick={() => setView("cart")}>
          <span>▤</span>
          <b>{t("cart")}</b>
          <em>{cart.reduce((sum, item) => sum + item.quantity, 0)}</em>
        </button>
      )}

      {error && <div className="public-error">{error}</div>}
      {view === "restaurants" && (
        <RestaurantDirectory
          restaurants={restaurants}
          loading={loading}
          onSelect={openRestaurant}
        />
      )}
      {view === "menu" && selected && (
        <RestaurantMenu
          restaurant={selected}
          menu={menu}
          loading={loading}
          cartCount={cart.reduce((sum, item) => sum + item.quantity, 0)}
          onAdd={addToCart}
          onCart={() => setView("cart")}
        />
      )}
      {view === "cart" && selected && (
        <CartPage
          restaurant={selected}
          cart={cart}
          total={total}
          onQuantity={updateQuantity}
          onBack={() => setView("menu")}
          onOrderCreated={(order) => setTrackingToken(order.tracking_token || "")}
        />
      )}
      {view === "tracking" && <OrderTrackingPage onOrderLookup={setTrackingToken} />}

      {selected && (
        <ChatWidget key={selected.id} restaurant={selected} cart={cart}
          trackingToken={trackingToken} onCartAction={applyChatCartAction}
          onMenu={() => setView("menu")} onCart={() => setView("cart")}
          onTracking={() => setView("tracking")} />
      )}
    </main>
  );
}

function RestaurantDirectory({ restaurants, loading, onSelect }) {
  return (
    <section className="public-directory">
      <div className="public-hero">
        <div className="eyebrow">RESTAURANTES CERCA DE TI</div>
        <h1>Encuentra tu próximo<br /><span>plato favorito.</span></h1>
        <p>Explora menús reales y realiza tu pedido sin salir de la plataforma.</p>
      </div>
      {loading ? (
        <div className="public-loading">Cargando restaurantes...</div>
      ) : restaurants.length === 0 ? (
        <div className="public-empty">
          <span>⌕</span>
          <h2>No hay restaurantes disponibles</h2>
          <p>Vuelve pronto para descubrir nuevos espacios.</p>
        </div>
      ) : (
        <div className="restaurant-grid">
          {restaurants.map((restaurant) => (
            <button className="restaurant-card" key={restaurant.id} onClick={() => onSelect(restaurant)}>
              <div className="restaurant-card-cover">
                {restaurant.logo_url ? (
                  <img src={restaurant.logo_url} alt={`Logo de ${restaurant.name}`} />
                ) : (
                  <span aria-label="Logo predeterminado">✦</span>
                )}
              </div>
              <div className="restaurant-card-body">
                <small>{restaurant.business_type}</small>
                <h2>{restaurant.name}</h2>
                <p>{restaurant.description || "Consulta el menú y realiza tu pedido."}</p>
                <span className="restaurant-card-link">Ver menú →</span>
              </div>
            </button>
          ))}
        </div>
      )}
    </section>
  );
}

function RestaurantMenu({ restaurant, menu, loading, cartCount, onAdd, onCart }) {
  return (
    <section className="public-menu">
      <button className="public-back" onClick={() => window.location.assign("/explorar")}>
        ← Todos los restaurantes
      </button>
      <div className="public-menu-heading">
        <div>
          {restaurant.logo_url ? (
            <img className="restaurant-menu-logo" src={restaurant.logo_url} alt={`Logo de ${restaurant.name}`} />
          ) : (
            <div className="restaurant-menu-logo default">✦</div>
          )}
          <small>{restaurant.business_type}</small>
          <h1>{restaurant.name}</h1>
          <p>{restaurant.description || "Menu disponible para pedidos."}</p>
        </div>
        {cartCount > 0 && (
          <button className="primary-button" onClick={onCart}>
            Ver carrito · {cartCount}
          </button>
        )}
      </div>
      {loading ? (
        <div className="public-loading">Cargando menú...</div>
      ) : menu.length === 0 ? (
        <div className="public-empty">
          <h2>El menú aún no tiene productos disponibles</h2>
        </div>
      ) : (
        <div className="product-grid">
          {menu.map((product) => (
            <article className="product-card" key={product.id}>
              <div className="product-card-icon">
                {product.image_url ? (
                  <img src={product.image_url} alt={product.name} />
                ) : (
                  <span>✦</span>
                )}
              </div>
              <div>
                <h2>{product.name}</h2>
                <p>{product.description || "Disponible para pedir."}</p>
              </div>
              <footer>
                <strong>{money(product.price)}</strong>
                <button onClick={() => onAdd(product)}>Agregar +</button>
              </footer>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}

function CartPage({ restaurant, cart, total, onQuantity, onBack, onOrderCreated }) {
  const [form, setForm] = useState({ customer_phone: "", delivery_address: "", notes: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [created, setCreated] = useState(null);

  const submit = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const order = await createPublicOrder({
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
        total={total}
        cart={cart}
        restaurant={restaurant}
      />
    );
  }

  if (cart.length === 0) {
    return (
      <section className="public-empty">
        <h2>Tu carrito está vacío</h2>
        <button className="primary-button" onClick={onBack}>Volver al menú</button>
      </section>
    );
  }

  return (
    <section className="cart-layout">
      <div className="cart-items">
        <button className="public-back" onClick={onBack}>← Volver al menú</button>
        <h1>Tu pedido</h1>
        <p className="cart-restaurant">De {restaurant.name}</p>
        {cart.map((item) => (
          <article className="cart-item" key={item.id}>
            <div>
              <h2>{item.name}</h2>
              <span>{money(item.price)} c/u</span>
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
        <h2>Datos de entrega</h2>
        {error && <p className="public-error-inline">{error}</p>}
        <label>
          Teléfono
          <input
            value={form.customer_phone}
            onChange={(event) => setForm({ ...form, customer_phone: event.target.value })}
            placeholder="+57 300 000 0000"
            required
          />
        </label>
        <label>
          Dirección
          <input
            value={form.delivery_address}
            onChange={(event) => setForm({ ...form, delivery_address: event.target.value })}
            placeholder="Dirección de entrega"
            required
          />
        </label>
        <label>
          Notas
          <textarea
            value={form.notes}
            onChange={(event) => setForm({ ...form, notes: event.target.value })}
            placeholder="Instrucciones opcionales"
          />
        </label>
        <div className="cart-total">
          <span>Total</span>
          <strong>{money(total)}</strong>
        </div>
        <button className="primary-button" disabled={loading}>
          {loading ? "Creando pedido..." : "Confirmar pedido"}
        </button>
      </form>
    </section>
  );
}

function SimulatedPayment({ order, total, cart, restaurant }) {
  const [method, setMethod] = useState("Tarjeta demostrativa");
  const [processing, setProcessing] = useState(false);
  const [result, setResult] = useState(null);

  const pay = async (approved) => {
    setProcessing(true);
    setResult(null);
    await new Promise((resolve) => window.setTimeout(resolve, 900));
    try {
      setResult(await simulatePayment(order.tracking_token, {
        method,
        approve: approved,
      }));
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
        <div className="eyebrow">PAGO APROBADO · DEMOSTRACIÓN</div>
        <h1>¡Pago simulado aprobado!</h1>
        <p>El pedido fue confirmado y comenzará su recorrido automático.</p>
        <code>{order.tracking_token}</code>
        <button className="primary-button" onClick={() => window.location.assign("/pedido")}>
          Consultar seguimiento
        </button>
      </section>
    );
  }

  if (result && result.error) {
    return (
      <section className="order-result payment-result">
        <div className="eyebrow">RESULTADO DEL PAGO</div>
        <h1>No se pudo completar</h1>
        <p className="public-error-inline">{result.error}</p>
      </section>
    );
  }

  if (result?.approved === false) {
    return (
      <section className="order-result payment-result">
        <span className="payment-rejected">×</span>
        <div className="eyebrow">PAGO RECHAZADO · DEMOSTRACIÓN</div>
        <h1>El pago fue rechazado</h1>
        <p>Ninguna cuenta financiera fue utilizada ni se almacenaron datos bancarios.</p>
        <button className="primary-button" onClick={() => setResult(null)}>
          Intentar nuevamente
        </button>
      </section>
    );
  }

  return (
    <section className="payment-layout">
      <div className="payment-card">
        <div className="eyebrow">PASARELA DE DEMOSTRACIÓN</div>
        <h1>Completa el pago simulado</h1>
        <p>Esta experiencia no procesa dinero real ni solicita datos financieros.</p>
        <div className="payment-methods">
          {["Tarjeta demostrativa", "Billetera de prueba", "Efectivo contra entrega"].map((item) => (
            <button
              type="button"
              className={method === item ? "active" : ""}
              onClick={() => setMethod(item)}
              key={item}
            >
              {item}
            </button>
          ))}
        </div>
        <div className="payment-actions">
          <button className="primary-button" disabled={processing} onClick={() => pay(true)}>
            {processing ? "Procesando..." : "Simular pago aprobado"}
          </button>
          <button className="secondary-button" disabled={processing} onClick={() => pay(false)}>
            Simular rechazo
          </button>
        </div>
      </div>
      <aside className="payment-summary">
        <span className="eyebrow">RESUMEN</span>
        <h2>{restaurant.name}</h2>
        {cart.map((item) => (
          <div key={item.id}>
            <span>{item.quantity} × {item.name}</span>
            <strong>{money(item.price * item.quantity)}</strong>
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

function OrderTrackingPage({ onOrderLookup }) {
  const [token, setToken] = useState("");
  const [order, setOrder] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [confirming, setConfirming] = useState(false);
  const [confirmationMessage, setConfirmationMessage] = useState("");

  useEffect(() => {
    if (!token || token.length < 32) return undefined;
    if (!order) return undefined;
    const refresh = async () => {
      try {
        setOrder(await trackPublicOrder(token.trim()));
        setNotifications(await getOrderNotifications(token.trim()));
      } catch {
        // Keep the last known state if a temporary refresh fails.
      }
    };
    const interval = window.setInterval(refresh, 5000);
    return () => window.clearInterval(interval);
  }, [token, Boolean(order)]);

  const lookup = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const nextOrder = await trackPublicOrder(token.trim());
      onOrderLookup(token.trim());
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
    ["pendiente", "Pendiente"],
    ["aceptado", "Aceptado"],
    ["en_preparacion", "En preparación"],
    ["listo_despacho", "Listo"],
    ["en_camino", "En camino"],
    ["entregado", "Entregado"],
  ];
  const currentIndex = order ? steps.findIndex(([status]) => status === order.status) : -1;

  return (
    <section className="tracking-page">
      <div className="tracking-card">
        <div className="eyebrow">SEGUIMIENTO SEGURO</div>
        <h1>Consulta tu pedido</h1>
        <p>Ingresa el identificador generado al confirmar el pedido.</p>
        <form onSubmit={lookup}>
          <input
            value={token}
            onChange={(event) => setToken(event.target.value)}
            placeholder="Identificador del pedido"
            minLength={32}
            required
          />
          <button className="primary-button" disabled={loading}>
            {loading ? "Consultando..." : "Consultar"}
          </button>
        </form>
        {error && <p className="public-error-inline">{error}</p>}
        {order && (
          <div className="tracking-result">
            <div className="tracking-result-heading">
              <div>
                <small>{order.restaurant_name}</small>
                <h2>Pedido #{order.id}</h2>
              </div>
              <strong>{money(order.total)}</strong>
            </div>
            {order.status === "cancelado" ? (
              <div className="tracking-cancelled">Pedido cancelado</div>
            ) : (
              <div className="tracking-steps">
                {steps.map(([status, label], index) => (
                  <div className={index <= currentIndex ? "active" : ""} key={status}>
                    <span>{index <= currentIndex ? "✓" : index + 1}</span>
                    <b>{label}</b>
                  </div>
                ))}
              </div>
            )}
            <div className="tracking-items">
              {order.items.map((item) => (
                <div key={item.product_name}>
                  <span>{item.quantity} × {item.product_name}</span>
                  <strong>{money(item.unit_price * item.quantity)}</strong>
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
                      result.already_confirmed
                        ? "La recepción ya estaba confirmada."
                        : "Recepción confirmada. ¡Gracias por tu compra!",
                    );
                    setOrder(await trackPublicOrder(token.trim()));
                  } catch (err) {
                    setConfirmationMessage(err.message);
                  } finally {
                    setConfirming(false);
                  }
                }}
              >
                {confirming ? "Confirmando..." : "Confirmar que recibí mi pedido"}
              </button>
            )}
            {order.customer_confirmed && (
              <div className="delivery-confirmed">✓ Recepción confirmada por el cliente</div>
            )}
            {confirmationMessage && (
              <p className="tracking-confirmation">{confirmationMessage}</p>
            )}
            <SimulatedMap status={order.status} />
            <div className="order-notifications">
              <h3>Notificaciones</h3>
              {notifications.length === 0 ? (
                <p>Aún no hay novedades.</p>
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
    <section className="simulation-map" aria-label="Mapa simulado de seguimiento">
      <header>
        <div>
          <span className="eyebrow">SIMULACIÓN DE RECORRIDO</span>
          <h3>Ubicación del domicilio</h3>
        </div>
        <b>{status === "entregado" ? "Destino alcanzado" : "Trayecto demostrativo"}</b>
      </header>
      <div className="map-canvas">
        <span className="map-road road-one" />
        <span className="map-road road-two" />
        <div className="map-marker restaurant-marker">⌂<small>Restaurante</small></div>
        <div
          className={`map-marker courier-marker ${status === "en_camino" ? "moving" : ""}`}
          style={{ left: `${progress}%` }}
        >
          ◉<small>Domiciliario</small>
        </div>
        <div className="map-marker destination-marker">⚑<small>Destino</small></div>
      </div>
      <p>Las ubicaciones son ficticias y no representan GPS ni seguimiento real.</p>
    </section>
  );
}

function ChatWidget({ restaurant, cart, trackingToken, onCartAction, onMenu, onCart, onTracking }) {
  const [open, setOpen] = useState(false);
  const [message, setMessage] = useState("");
  const [sessionId, setSessionId] = useState("");
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content: `¡Hola! Soy el asistente de ${restaurant.name}. ¿Qué te gustaría saber?`,
    },
  ]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const inFlight = useRef(false);
  const controller = useRef(null);
  const mounted = useRef(true);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      controller.current?.abort();
    };
  }, []);

  const sendMessage = async (text, productId = null) => {
    text = text.trim();
    if (!text || loading || inFlight.current) return;
    inFlight.current = true;
    controller.current = new AbortController();
    setMessages((current) => [...current, { role: "user", content: text }, { role: "assistant", content: "" }]);
    setMessage("");
    setLoading(true);
    setError("");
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
        onCartAction(response.cart_action);
        setMessages((current) => current.map((item, index) =>
          index === current.length - 1
            ? { ...item, products: response.products || [], actions: response.actions || [] }
            : item
        ));
      }
    } catch (err) {
      if (mounted.current) {
        setMessages((current) => current.slice(0, -1));
        setError(err.name === "AbortError" ? "La respuesta fue cancelada." : err.message);
      }
    } finally {
      inFlight.current = false;
      controller.current = null;
      if (mounted.current) setLoading(false);
    }
  };

  const toggleChat = () => {
    if (open) controller.current?.abort();
    setOpen((value) => !value);
  };

  return (
    <>
      {open && (
        <section className="chat-panel" aria-label={`Chat con ${restaurant.name}`}>
          <header>
            <div>
              <span className="chat-avatar">✦</span>
              <div>
                <strong>Asistente de {restaurant.name}</strong>
                <small>Asistente del restaurante</small>
              </div>
            </div>
            <button aria-label="Cerrar chat" onClick={toggleChat}>×</button>
          </header>
          <div className="chat-messages">
            {messages.filter((item) => item.content).map((item, index) => (
              <div className={`chat-message ${item.role}`} key={`${item.role}-${index}`}>
                <span>{item.content}</span>
                {item.products?.length > 0 && (
                  <div className="chat-products">
                    {item.products.map((product) => (
                      <div className="chat-product" key={product.id}>
                        {product.image_url && <img src={product.image_url} alt="" />}
                        <div><strong>{product.name}</strong><small>{money(product.price)} · {product.available ? "Disponible" : "No disponible"}</small></div>
                        {product.available && <button type="button" disabled={loading}
                          onClick={() => sendMessage(`Agregar ${product.name}`, product.id)}>Agregar</button>}
                      </div>
                    ))}
                  </div>
                )}
                {item.actions?.length > 0 && (
                  <div className="chat-actions">
                    {item.actions.includes("menu") && <button type="button" onClick={() => { toggleChat(); onMenu(); }}>Ver menú</button>}
                    {item.actions.includes("cart") && <button type="button" onClick={() => { toggleChat(); onCart(); }}>Ver carrito</button>}
                    {item.actions.includes("tracking") && <button type="button" onClick={() => { toggleChat(); onTracking(); }}>Seguir pedido</button>}
                  </div>
                )}
              </div>
            ))}
            {loading && <div className="chat-message assistant" role="status">Escribiendo...</div>}
            {error && <div className="chat-error">{error}</div>}
          </div>
          <form onSubmit={(event) => { event.preventDefault(); sendMessage(message); }}>
            <input
              value={message}
              onChange={(event) => setMessage(event.target.value)}
              placeholder="Escribe tu pregunta..."
              maxLength={2000}
            />
            <button aria-label="Enviar" disabled={loading}>→</button>
          </form>
        </section>
      )}
      <button className="chat-fab" onClick={toggleChat} aria-label={open ? "Cerrar asistente" : "Abrir asistente"}>
        {open ? "×" : "✦"}
      </button>
    </>
  );
}
