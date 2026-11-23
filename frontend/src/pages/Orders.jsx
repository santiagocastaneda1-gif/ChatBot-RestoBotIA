import { useEffect, useState } from "react";
import { getOrders, updateOrderStatus } from "../api.js";

const COLUMNS = [
  { status: "pendiente", label: "Pendiente" },
  { status: "aceptado", label: "Aceptado" },
  { status: "recibido", label: "Recibido" },
  { status: "en_preparacion", label: "En preparación" },
  { status: "en_camino", label: "En camino" },
  { status: "entregado", label: "Entregado" },
];

const NEXT_STATUS = {
  pendiente: "aceptado",
  aceptado: "recibido",
  recibido: "en_preparacion",
  en_preparacion: "en_camino",
  en_camino: "entregado",
  entregado: null,
};

export default function OrdersPage() {
  const [orders, setOrders] = useState([]);
  const [error, setError] = useState(null);

  const loadOrders = () => {
    getOrders().then(setOrders).catch((err) => setError(err.message));
  };

  useEffect(() => {
    loadOrders();
    const interval = setInterval(loadOrders, 15000); // refresco pasivo, sin recargar
    return () => clearInterval(interval);
  }, []);

  const advance = async (order) => {
    const next = NEXT_STATUS[order.status];
    if (!next) return;
    await updateOrderStatus(order.id, next);
    loadOrders();
  };

  if (error) return <p className="error">Error: {error} (¿el backend está corriendo?)</p>;

  return (
    <section>
      <div className="section-heading">
        <h2>Pedidos</h2>
        <p>Cada ticket avanza de izquierda a derecha conforme se prepara y despacha.</p>
      </div>

      <div className="ticket-board">
        {COLUMNS.map((col) => {
          const columnOrders = orders.filter((o) => o.status === col.status);
          return (
            <div key={col.status} className="ticket-column">
              <div className="ticket-column-header">
                <span>{col.label}</span>
                <span className="ticket-count">{columnOrders.length}</span>
              </div>

              <div className="ticket-column-body">
                {columnOrders.length === 0 && <p className="ticket-empty">Sin pedidos aquí.</p>}
                {columnOrders.map((order) => (
                  <div key={order.id} className="ticket">
                    <div className="ticket-top">
                      <span className="ticket-id">#{order.id}</span>
                      <span className="ticket-total">${order.total?.toFixed(2)}</span>
                    </div>
                    <p className="ticket-phone">{order.customer_phone}</p>
                    <p className="ticket-address">{order.delivery_address}</p>
                    {order.notes && <p className="ticket-notes">"{order.notes}"</p>}

                    {NEXT_STATUS[order.status] && (
                      <button className="ticket-advance" onClick={() => advance(order)}>
                        Mover a {COLUMNS.find((c) => c.status === NEXT_STATUS[order.status]).label} →
                      </button>
                    )}
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
