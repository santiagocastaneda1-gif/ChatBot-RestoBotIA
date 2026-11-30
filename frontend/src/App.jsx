import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { getSession, clearSession } from "./auth.js";
import LandingPage from "./pages/Landing.jsx";
import DashboardPage from "./pages/Dashboard.jsx";
import OrdersPage from "./pages/Orders.jsx";
import MenuPage from "./pages/Menu.jsx";
import HandoffPage from "./pages/Handoff.jsx";
import PublicExperiencePage from "./pages/PublicExperience.jsx";
import ExperienceChooserPage from "./pages/ExperienceChooser.jsx";
import { deleteAccount } from "./api.js";
import RestaurantSettingsPage from "./pages/RestaurantSettings.jsx";
import PreferenceControls from "./components/PreferenceControls.jsx";
import { t, usePreferences } from "./preferences.js";
import PublicHeader from "./components/PublicHeader.jsx";

const ALL_TABS = {
  dashboard: { label: "Dashboard", icon: "◆", Component: DashboardPage, roles: ["admin", "staff"] },
  orders: { label: "Pedidos", icon: "▤", Component: OrdersPage, roles: ["admin", "staff"] },
  menu: { label: "Menú", icon: "☰", Component: MenuPage, roles: ["admin"] },
  handoff: { label: "Atención humana", icon: "●", Component: HandoffPage, roles: ["admin", "staff"] },
  settings: { label: "Mi restaurante", icon: "✦", Component: RestaurantSettingsPage, roles: ["admin"] },
};

export default function App() {
  usePreferences();
  const [session, setSession] = useState(getSession());
  const [tab, setTab] = useState("dashboard");
  const [showOptions, setShowOptions] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { pathname: path } = useLocation();
  const navigate = useNavigate();

  if (path.startsWith("/explorar") || path.startsWith("/pedido")) {
    return <PublicExperiencePage />;
  }
  if (!session) {
    // The public root is the product's marketing homepage, not the role chooser.
    // Keep the chooser available as an explicit secondary route.
    if (path === "/" || path === "/planes" || path === "/login" || path === "/crear-restaurante") {
      return (
        <LandingPage
          key={path}
          onLogin={setSession}
          initialView={path === "/login" ? "login" : path === "/crear-restaurante" ? "setup" : "landing"}
        />
      );
    }
    if (path === "/acceso" || path === "/elegir-experiencia") {
      return <><PublicHeader /><ExperienceChooserPage /></>;
    }
    return <LandingPage onLogin={setSession} initialView="landing" />;
  }

  const visibleTabs = Object.entries(ALL_TABS).filter(([, t]) => t.roles.includes(session.role));
  const active = ALL_TABS[tab]?.roles.includes(session.role) ? tab : visibleTabs[0][0];
  const { Component } = ALL_TABS[active];

  const handleLogout = () => {
    clearSession();
    setSession(null);
    navigate("/", { replace: true });
  };

  const handleDeleteAccount = async () => {
    if (!window.confirm(t("Esta acción eliminará tu cuenta, restaurante, productos, pedidos y conversaciones. No se puede deshacer. ¿Continuar?"))) return;
    try {
      await deleteAccount();
      clearSession();
      setSession(null);
    } catch (error) {
      window.alert(error.message || t("No se pudo eliminar la cuenta."));
    }
  };

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="sidebar-heading">
          <div className="sidebar-brand">
            <span className="sidebar-mark">✦</span>
            <div>
              <strong>RestoBot <em>AI</em></strong>
              <span className="sidebar-subtitle">{t("Centro de operaciones")}</span>
            </div>
          </div>
          <button className="sidebar-toggle" type="button" aria-expanded={sidebarOpen}
            aria-controls="owner-navigation" onClick={() => setSidebarOpen((open) => !open)}>
            {t(sidebarOpen ? "Cerrar" : "Menú")} <span aria-hidden="true">{sidebarOpen ? "×" : "☰"}</span>
          </button>
        </div>

        <div id="owner-navigation" className={`sidebar-menu${sidebarOpen ? " is-open" : ""}`}>
          <nav className="sidebar-nav" aria-label={t("Navegación del restaurante")}>
            {visibleTabs.map(([key, item]) => (
              <button
                key={key}
                className={active === key ? "active" : ""}
                onClick={() => { setTab(key); setSidebarOpen(false); }}
              >
                <span className="nav-icon">{item.icon}</span>
                {t(item.label)}
              </button>
            ))}
            <Link to="/explorar" onClick={() => setSidebarOpen(false)}>{t("⌕ Experiencia cliente")}</Link>
          </nav>

          <div className="sidebar-footer">
            <div className="session-info">
              <span className="session-user">{session.username}</span>
              <span className={`role-badge role-${session.role}`}>{session.role}</span>
            </div>
            <button className="logout-btn" onClick={handleLogout}>
              {t("Cerrar sesión")}
            </button>
            {session.role === "admin" && (
              <button className="account-options-btn" onClick={() => setShowOptions(true)}>
                {t("Opciones de cuenta")}
              </button>
            )}
          </div>
        </div>
      </aside>

      <main className="content">
        <div className="workspace-bar">
          <div><span className="workspace-kicker">{t("ESPACIO DEL RESTAURANTE")}</span><strong>{session.restaurantName || t("Mi restaurante")}</strong></div>
          <div className="workspace-actions">
            <PreferenceControls compact />
            <span className="workspace-status"><i /> {t("Servicio activo")}</span>
          </div>
        </div>
        <Component userRole={session.role} />
      </main>
      {showOptions && (
        <div className="modal-backdrop" role="presentation" onClick={() => setShowOptions(false)}>
          <section className="account-modal" role="dialog" aria-modal="true" aria-labelledby="account-options-title" onClick={(event) => event.stopPropagation()}>
            <button className="modal-close" onClick={() => setShowOptions(false)} aria-label={t("Cerrar opciones")}>×</button>
            <span className="eyebrow">{t("OPCIONES DE CUENTA")}</span>
            <h2 id="account-options-title">{t("Gestiona tu espacio")}</h2>
            <p>{t("Desde aquí puedes cerrar sesión o eliminar permanentemente la cuenta y los datos de tu restaurante.")}</p>
            <button className="delete-account-btn" onClick={handleDeleteAccount}>{t("Eliminar cuenta y restaurante")}</button>
          </section>
        </div>
      )}
    </div>
  );
}
