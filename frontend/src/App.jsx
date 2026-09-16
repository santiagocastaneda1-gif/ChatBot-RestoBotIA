import { useState } from "react";
import OrdersPage from "./pages/Orders.jsx";
import MenuPage from "./pages/Menu.jsx";

export default function App() {
  const [tab, setTab] = useState("orders");

  return (
    <div className="app">
      <header className="app-header">
        <h1>RestoBot IA — Panel Admin</h1>
        <nav>
          <button className={tab === "orders" ? "active" : ""} onClick={() => setTab("orders")}>
            Pedidos
          </button>
          <button className={tab === "menu" ? "active" : ""} onClick={() => setTab("menu")}>
            Menú
          </button>
        </nav>
      </header>

      <main>{tab === "orders" ? <OrdersPage /> : <MenuPage />}</main>
    </div>
  );
}
