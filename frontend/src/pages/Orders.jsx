import { useEffect, useState } from "react";
import { getOrders } from "../api.js";

const LABELS = {
  pendiente: "Recibido", recibido: "Recibido", aceptado: "Confirmado",
  en_preparacion: "En preparación", listo_despacho: "Listo",
  en_camino: "En camino", entregado: "Entregado", cancelado: "Cancelado",
};

export default function OrdersPage() {
  const [orders, setOrders] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState("pending");

  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const result = await getOrders();
        if (active) { setOrders(result); setError(""); }
      } catch (err) {
        if (active) setError(err.message);
      } finally {
        if (active) setLoading(false);
      }
    };
    load();
    const interval = window.setInterval(load, 5000);
    return () => { active = false; window.clearInterval(interval); };
  }, []);

  const visible = orders.filter((order) => {
    const completed = ["entregado", "cancelado"].includes(order.status);
    return filter === "all" || (filter === "completed" ? completed : !completed);
  });

  return (
    <section className="orders-page">
      <div className="section-heading">
        <div className="eyebrow">OPERACIÓN DEL RESTAURANTE</div>
        <h2>Pedidos</h2>
        <p>Consulta los detalles y el progreso automático de cada pedido simulado.</p>
      </div>
      <div className="order-filters" aria-label="Filtrar pedidos">
        {[["pending", "Pendientes"], ["completed", "Finalizados"], ["all", "Todos"]].map(([value, label]) => (
          <button key={value} className={filter === value ? "active" : ""}
            aria-pressed={filter === value} onClick={() => setFilter(value)}>{label}</button>
        ))}
      </div>
      {error && <p className="public-error-inline" role="alert">{error}</p>}
      {loading ? <div className="public-loading">Cargando pedidos...</div> : visible.length === 0 ? (
        <div className="public-empty"><h3>No hay pedidos en esta sección</h3><p>Los nuevos pedidos aparecerán aquí.</p></div>
      ) : (
        <div className="orders-list">
          {visible.map((order) => (
            <article className="order-admin-card" key={order.id}>
              <header>
                <div><small>PEDIDO</small><h3>#{order.id}</h3></div>
                <span className="order-status">{LABELS[order.status] || order.status}</span>
                <strong>${Number(order.total).toFixed(2)}</strong>
              </header>
              <p>{order.customer_phone} · {order.delivery_address}</p>
              {order.notes && <p>Nota: {order.notes}</p>}
              <ul>{order.items.map((item, index) => (
                <li key={`${item.product_id}-${index}`}>
                  <span>{item.quantity} × {item.product_name}</span>
                  {item.unit_price != null && <span>${(item.quantity * item.unit_price).toFixed(2)}</span>}
                </li>
              ))}</ul>
              <details>
                <summary>Historial de seguimiento</summary>
                {order.history.length ? <ol>{order.history.map((entry, index) => (
                  <li key={`${entry.event_type}-${index}`}>{entry.title} · {new Date(entry.created_at + (entry.created_at.endsWith("Z") || entry.created_at.includes("+") ? "" : "Z")).toLocaleString()}</li>
                ))}</ol> : <p>Este pedido no tiene historial registrado.</p>}
              </details>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
