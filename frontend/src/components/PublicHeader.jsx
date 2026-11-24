import { useState } from "react";
import { Link } from "react-router-dom";
import PreferenceControls from "./PreferenceControls.jsx";

export default function PublicHeader({ cartCount }) {
  const [open, setOpen] = useState(false);
  return (
    <header className="public-nav">
      <Link className="brand-lockup" to="/">
        <span className="brand-symbol">✦</span>
        <span><strong>RestoBot</strong> <em>AI</em></span>
      </Link>
      <button className="public-nav-toggle" type="button" aria-expanded={open}
        aria-label={open ? "Cerrar navegación" : "Abrir navegación"}
        aria-controls="public-navigation" onClick={() => setOpen(!open)}>
        {open ? "Cerrar" : "Menú"} <span aria-hidden="true">{open ? "×" : "☰"}</span>
      </button>
      <nav id="public-navigation" className={open ? "is-open" : ""} aria-label="Navegación de clientes"
        onClick={() => setOpen(false)}>
        <Link to="/">Inicio</Link>
        <Link to="/explorar">Restaurantes</Link>
        <Link to="/explorar?vista=menu">Menú</Link>
        <Link to="/explorar?vista=cart">Carrito{cartCount != null ? ` (${cartCount})` : ""}</Link>
        <Link to="/pedido">Mis pedidos</Link>
        <Link to="/explorar?vista=chat">Asistente</Link>
        <Link className="public-admin-link" to="/login">Soy restaurante</Link>
      </nav>
      <PreferenceControls compact />
    </header>
  );
}
