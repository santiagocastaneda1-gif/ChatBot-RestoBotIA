import { formatMoney } from "../utils/money.js";
import { t } from "../preferences.js";
import { useEffect, useMemo, useState } from "react";
import { getStats } from "../api.js";

const STATUS_LABELS = {
  pendiente: "Pendientes", recibido: "Recibidos", aceptado: "Confirmados",
  en_preparacion: "En preparación", listo_despacho: "Listos para entregar",
  en_camino: "En camino", entregado: "Entregados", cancelado: "Cancelados",
};

export default function DashboardPage() {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState(null);
  const [updatedAt, setUpdatedAt] = useState(null);

  useEffect(() => {
    let active = true;
    const load = () => getStats().then((data) => {
      if (!active) return;
      setStats(data);
      setError(null);
      setUpdatedAt(new Date());
    }).catch((err) => { if (active) setError(err.message); });
    load();
    const timer = window.setInterval(load, 30000);
    return () => { active = false; window.clearInterval(timer); };
  }, []);

  const statuses = useMemo(() => {
    if (!stats?.by_status) return [];
    return Object.entries(stats.by_status)
      .map(([key, count]) => ({ key, label: STATUS_LABELS[key] || key.replaceAll("_", " "), count: Number(count) || 0 }))
      .sort((a, b) => b.count - a.count);
  }, [stats]);
  const activeOrders = statuses.filter(({ key }) => !["entregado", "cancelado"].includes(key))
    .reduce((sum, item) => sum + item.count, 0);
  const maxStatus = Math.max(1, ...statuses.map((item) => item.count));

  if (error && !stats) return <section className="dashboard-page"><div className="dashboard-error"><span>!</span><h2>{t("No pudimos cargar el resumen")}</h2><p>{error}</p><button onClick={() => getStats().then(setStats).catch((err) => setError(err.message))}>{t("Intentar de nuevo")}</button></div></section>;
  if (!stats) return <section className="dashboard-page"><div className="dashboard-loading"><span className="loading-orb" />{t("Preparando tu espacio de trabajo...")}</div></section>;

  return (
    <section className="dashboard-page">
      <div className="dashboard-welcome">
        <div className="dashboard-welcome-copy">
          <span className="eyebrow"><i className="eyebrow-pulse" /> {t("VISTA GENERAL")}</span>
          <h1>{t("Tu restaurante, en orden.")}</h1>
          <p>{t("Toda tu operación en un solo lugar. Esto es lo que está pasando hoy.")}</p>
          <div className="dashboard-live-note"><span className="live-dot" /> {t("Datos actualizados automáticamente")}</div>
        </div>
        <div className="welcome-illustration" aria-hidden="true">
          <div className="welcome-orbit orbit-one" /><div className="welcome-orbit orbit-two" />
          <div className="welcome-plate"><span>✦</span></div>
          <span className="welcome-spark spark-one">✧</span><span className="welcome-spark spark-two">✦</span>
        </div>
      </div>

      <div className="dashboard-section-top">
        <div><span className="eyebrow">{t("INDICADORES CLAVE")}</span><h2>{t("Rendimiento del negocio")}</h2></div>
        <span className="dashboard-updated">{updatedAt ? `${t("Actualizado")} · ${updatedAt.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}` : ""}</span>
      </div>
      <div className="stats-grid dashboard-metrics">
        <MetricCard icon="▤" tone="orange" label={t("Pedidos de hoy")} value={stats.orders_today} detail={t("Actividad del día")} />
        <MetricCard icon="$" tone="green" label={t("Ingresos de hoy")} value={formatMoney(stats.revenue_today)} detail={t("Ventas registradas hoy")} />
        <MetricCard icon="◷" tone="blue" label={t("Pedidos totales")} value={stats.orders_total} detail={t("Historial del restaurante")} />
        <MetricCard icon="↗" tone="violet" label={t("Ingresos totales")} value={formatMoney(stats.revenue_total)} detail={t("Ingresos acumulados")} />
      </div>

      <div className="dashboard-lower-grid">
        <article className="dashboard-panel status-panel">
          <div className="panel-heading"><div><span className="eyebrow">{t("SEGUIMIENTO")}</span><h2>{t("Pedidos por estado")}</h2></div><span className="panel-icon">◉</span></div>
          {statuses.length === 0 ? <div className="dashboard-blank"><span>◌</span><strong>{t("Aún no hay pedidos")}</strong><p>{t("Cuando recibas pedidos, aquí verás su distribución.")}</p></div> : (
            <div className="status-analytics">
              {statuses.map(({ key, label, count }, index) => (
                <div className="status-analytic-row" key={key}>
                  <div className="status-analytic-label"><span className={`status-dot status-${key}`} /><span>{t(label)}</span><strong>{count}</strong></div>
                  <div className="status-track"><span className={`status-fill status-fill-${index % 5}`} style={{ width: `${Math.max(4, (count / maxStatus) * 100)}%` }} /></div>
                </div>
              ))}
            </div>
          )}
        </article>
        <article className="dashboard-panel operations-panel">
          <div className="panel-heading"><div><span className="eyebrow">{t("EN ESTE MOMENTO")}</span><h2>{t("Estado de la operación")}</h2></div><span className="panel-icon">✧</span></div>
          <div className="operation-highlight"><div className="operation-ring"><strong>{activeOrders}</strong><span>{t("activos")}</span></div><div><strong>{t("Pedidos en proceso")}</strong><p>{t("Pedidos que todavía requieren seguimiento o entrega.")}</p></div></div>
          <div className="operation-divider" />
          <div className="operation-foot"><span className="live-dot" /><span>{t("Panel conectado")}</span><small>{t("Sincronización automática")}</small></div>
        </article>
      </div>
    </section>
  );
}

function MetricCard({ icon, tone, label, value, detail }) {
  return <article className={`stat-card metric-card metric-${tone}`}><div className="metric-top"><span className="metric-icon">{icon}</span><span className="metric-arrow">↗</span></div><strong className="stat-value">{value}</strong><span className="stat-label">{label}</span><span className="metric-detail">{detail}</span></article>;
}
