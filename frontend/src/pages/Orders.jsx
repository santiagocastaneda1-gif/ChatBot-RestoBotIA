import { useEffect, useRef, useState } from "react";
import { archiveOrderHistory, getOrders } from "../api.js";

const LABELS = {
  pendiente: "Recibido", recibido: "Recibido", aceptado: "Confirmado",
  en_preparacion: "En preparación", listo_despacho: "Listo",
  en_camino: "En camino", entregado: "Entregado", cancelado: "Cancelado",
};

export default function OrdersPage({ userRole }) {
  const [orders, setOrders] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState("pending");
  const [selected, setSelected] = useState([]);
  const [confirming, setConfirming] = useState(false);
  const [archiving, setArchiving] = useState(false);
  const [notice, setNotice] = useState("");
  const [archiveError, setArchiveError] = useState("");
  const requestVersion = useRef(0);
  const cancelRef = useRef(null);
  const archiveButtonRef = useRef(null);

  useEffect(() => {
    let active = true;
    const load = async () => {
      const version = ++requestVersion.current;
      try {
        const result = await getOrders();
        if (active && version === requestVersion.current) { setOrders(result); setError(""); }
      } catch (err) {
        if (active && version === requestVersion.current) setError(err.message);
      } finally {
        if (active && version === requestVersion.current) setLoading(false);
      }
    };
    load();
    const interval = window.setInterval(load, 5000);
    return () => { active = false; window.clearInterval(interval); };
  }, []);

  useEffect(() => {
    if (!confirming) return undefined;
    cancelRef.current?.focus();
    const handleKeyDown = (event) => {
      if (event.key === "Escape" && !archiving) setConfirming(false);
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [confirming, archiving]);

  const closeConfirmation = () => {
    setConfirming(false);
    archiveButtonRef.current?.focus();
  };

  const archiveSelected = async () => {
    setArchiving(true);
    setArchiveError("");
    setNotice("");
    try {
      const result = await archiveOrderHistory(selected);
      requestVersion.current += 1;
      setOrders((current) => current.filter((order) => !selected.includes(order.id)));
      setSelected([]);
      setConfirming(false);
      setNotice(`Se archivaron ${result.archived} pedidos. Se conservan para estadísticas y seguimiento.`);
      archiveButtonRef.current?.focus();
    } catch (err) {
      setArchiveError(err.message);
    } finally {
      setArchiving(false);
    }
  };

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
            aria-pressed={filter === value} onClick={() => { setFilter(value); setSelected([]); }}>{label}</button>
        ))}
      </div>
      {userRole === "admin" && filter === "completed" && (
        <div className="order-history-actions">
          <p>Selecciona los pedidos finalizados que quieras ocultar. Sus datos y estadísticas se conservan.</p>
          <button ref={archiveButtonRef} className="secondary-button" disabled={!selected.length || loading}
            onClick={() => { setArchiveError(""); setConfirming(true); }}>Limpiar historial de pedidos</button>
        </div>
      )}
      {notice && <p className="success-notice" role="status">{notice}</p>}
      {loading ? <div className="public-loading">Cargando pedidos...</div> : visible.length === 0 ? (
        <div className="public-empty"><h3>No hay pedidos en esta sección</h3><p>Los nuevos pedidos aparecerán aquí.</p></div>
      ) : (
        <div className="orders-list">
          {visible.map((order) => (
            <article className="order-admin-card" key={order.id}>
              {userRole === "admin" && filter === "completed" && (
                <label className="order-history-select">
                  <input type="checkbox" checked={selected.includes(order.id)}
                    onChange={(event) => setSelected((current) => event.target.checked
                      ? [...current, order.id] : current.filter((id) => id !== order.id))} />
                  Seleccionar pedido #{order.id}
                </label>
              )}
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
      {confirming && (
        <div className="modal-backdrop">
          <section className="account-modal" role="dialog" aria-modal="true"
            aria-labelledby="archive-orders-title" aria-describedby="archive-orders-description">
            <h2 id="archive-orders-title">¿Limpiar historial de pedidos?</h2>
            <p id="archive-orders-description">
              Se archivarán {selected.length} pedidos seleccionados. Sus datos se conservarán para estadísticas y seguimiento; los pedidos activos no se modificarán.
            </p>
            {archiveError && <p className="public-error-inline" role="alert">{archiveError}</p>}
            <div className="order-history-dialog-actions">
              <button ref={cancelRef} className="secondary-button" disabled={archiving}
                onClick={closeConfirmation}>Cancelar</button>
              <button className="primary-button" disabled={archiving}
                onClick={archiveSelected}>{archiving ? "Archivando..." : "Confirmar archivado"}</button>
            </div>
          </section>
        </div>
      )}
    </section>
  );
}
