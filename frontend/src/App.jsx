import { useState } from "react";
import { getSession, clearSession } from "./auth.js";
import LoginPage from "./pages/Login.jsx";
import LandingPage from "./pages/Landing.jsx";
import DashboardPage from "./pages/Dashboard.jsx";
import OrdersPage from "./pages/Orders.jsx";
import MenuPage from "./pages/Menu.jsx";
import HandoffPage from "./pages/Handoff.jsx";

const ALL_TABS = {
  dashboard: { label: "Dashboard", icon: "◆", Component: DashboardPage, roles: ["admin", "staff"] },
  orders: { label: "Pedidos", icon: "▤", Component: OrdersPage, roles: ["admin", "staff"] },
  menu: { label: "Menú", icon: "☰", Component: MenuPage, roles: ["admin"] },
  handoff: { label: "Atención humana", icon: "●", Component: HandoffPage, roles: ["admin"] },
};

export default function App() {
  const [session, setSession] = useState(getSession());
  const [tab, setTab] = useState("dashboard");

  if (!session) {
    return <LandingPage onLogin={setSession} />;
  }

  const visibleTabs = Object.entries(ALL_TABS).filter(([, t]) => t.roles.includes(session.role));
  const active = ALL_TABS[tab]?.roles.includes(session.role) ? tab : visibleTabs[0][0];
  const { Component } = ALL_TABS[active];

  const handleLogout = () => {
    clearSession();
    setSession(null);
  };

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <span className="sidebar-mark">✦</span>
          <div>
            <strong>RestoBot <em>IA</em></strong>
            <span className="sidebar-subtitle">Centro de operaciones</span>
          </div>
        </div>

        <nav className="sidebar-nav">
          {visibleTabs.map(([key, t]) => (
            <button
              key={key}
              className={active === key ? "active" : ""}
              onClick={() => setTab(key)}
            >
              <span className="nav-icon">{t.icon}</span>
              {t.label}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="session-info">
            <span className="session-user">{session.username}</span>
            <span className={`role-badge role-${session.role}`}>{session.role}</span>
          </div>
          <button className="logout-btn" onClick={handleLogout}>
            Cerrar sesión
          </button>
        </div>
      </aside>

      <main className="content">
        <div className="workspace-bar">
          <div><span className="workspace-kicker">ESPACIO DEL RESTAURANTE</span><strong>{session.restaurantName || "Mi restaurante"}</strong></div>
          <span className="workspace-status"><i /> Servicio activo</span>
        </div>
        <Component />
      </main>
    </div>
  );
}
