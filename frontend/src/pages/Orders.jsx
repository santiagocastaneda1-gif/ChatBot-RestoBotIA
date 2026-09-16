import { useEffect, useState } from "react";
import { getOrders, updateOrderStatus } from "../api.js";
import OrderCard from "../components/OrderCard.jsx";

const STATUSES = ["recibido", "en_preparacion", "en_camino", "entregado"];

export default function OrdersPage() {
  const [orders, setOrders] = useState([]);
  const [error, setError] = useState(null);

  const loadOrders = () => {
    getOrders().then(setOrders).catch((err) => setError(err.message));
  };

  useEffect(() => {
    loadOrders();
  }, []);

  const handleStatusChange = async (orderId, status) => {
    await updateOrderStatus(orderId, status);
    loadOrders();
  };

  if (error) return <p className="error">Error: {error} (¿el backend está corriendo?)</p>;

  return (
    <section>
      <h2>Pedidos entrantes</h2>
      {orders.length === 0 && <p>No hay pedidos todavía.</p>}
      <div className="order-list">
        {orders.map((order) => (
          <OrderCard
            key={order.id}
            order={order}
            statuses={STATUSES}
            onStatusChange={handleStatusChange}
          />
        ))}
      </div>
    </section>
  );
}
