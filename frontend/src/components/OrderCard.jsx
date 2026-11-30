import { formatMoney } from "../utils/money.js";
export default function OrderCard({ order, statuses, onStatusChange }) {
  return (
    <div className="order-card">
      <div className="order-card-header">
        <strong>Pedido #{order.id}</strong>
        <span>{formatMoney(order.total)}</span>
      </div>
      <p>📞 {order.customer_phone}</p>
      <p>📍 {order.delivery_address}</p>
      {order.notes && <p>📝 {order.notes}</p>}

      <select
        value={order.status}
        onChange={(e) => onStatusChange(order.id, e.target.value)}
      >
        {statuses.map((s) => (
          <option key={s} value={s}>
            {s.replace("_", " ")}
          </option>
        ))}
      </select>
    </div>
  );
}
