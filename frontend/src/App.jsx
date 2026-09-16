import { useState } from "react";
import DashboardPage from "./pages/Dashboard.jsx";
import OrdersPage from "./pages/Orders.jsx";
import MenuPage from "./pages/Menu.jsx";
import HandoffPage from "./pages/Handoff.jsx";

const TABS = {
  dashboard: { label: "Dashboard", Component: DashboardPage },
  orders: { label: "Pedidos", Component: OrdersPage },
  menu: { label: "Menú", Component: MenuPage },
  handoff: { label: "Atención humana", Component: HandoffPage },
};

export default function App() {
  const [tab, setTab] = useState("dashboard");
  const { Component } = TABS[tab];

  return (
    <div className="app">
      <header className="app-header">
        <h1>RestoBot IA — Panel Admin</h1>
        <nav>
          {Object.entries(TABS).map(([key, { label }]) => (
            <button
              key={key}
              className={tab === key ? "active" : ""}
              onClick={() => setTab(key)}
            >
              {label}
            </button>
          ))}
        </nav>
      </header>

      <main>
        <Component />
      </main>
    </div>
  );
}
