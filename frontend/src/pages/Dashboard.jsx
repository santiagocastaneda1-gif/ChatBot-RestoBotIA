import { t } from "../preferences.js";
import { useEffect, useState } from "react";
import { getStats } from "../api.js";

export default function DashboardPage() {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    getStats().then(setStats).catch((err) => setError(err.message));
  }, []);

  if (error) return <p className="error">Error: {error} ({t("¿el backend está corriendo?")})</p>;
  if (!stats) return <p>{t("Cargando...")}</p>;

  return (
    <section>
      <div className="section-heading">
        <h2>Dashboard</h2>
        <p>{t("Resumen del día para tomar el pulso del negocio de un vistazo.")}</p>
      </div>
      <div className="stats-grid">
        <StatCard label={t("Pedidos hoy")} value={stats.orders_today} />
        <StatCard label={t("Ingresos hoy")} value={`$${stats.revenue_today.toFixed(2)}`} />
        <StatCard label={t("Pedidos totales")} value={stats.orders_total} />
        <StatCard label={t("Ingresos totales")} value={`$${stats.revenue_total.toFixed(2)}`} />
      </div>

      <h3 style={{ fontFamily: "var(--font-display)", fontSize: "1rem", margin: "0 0 0.8rem" }}>
        {t("Pedidos por estado")}
      </h3>
      <ul className="status-breakdown">
        {Object.entries(stats.by_status).length === 0 && <li>{t("Todavía no hay pedidos.")}</li>}
        {Object.entries(stats.by_status).map(([status, count]) => (
          <li key={status}>
            <span className={`status-dot status-${status}`} /> {t(status.replaceAll("_", " "))}: {count}
          </li>
        ))}
      </ul>
    </section>
  );
}

function StatCard({ label, value }) {
  return (
    <div className="stat-card">
      <span className="stat-value">{value}</span>
      <span className="stat-label">{label}</span>
    </div>
  );
}
