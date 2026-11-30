import { t } from "../preferences.js";
import { useState } from "react";
import { Link } from "react-router-dom";
import PreferenceControls from "./PreferenceControls.jsx";

export default function PublicHeader({ cartCount }) {
  const [open, setOpen] = useState(false);
  return (
    <header className="public-nav">
      <Link className="brand-lockup" to="/">
        <span className="brand-symbol">✦</span>
        <span><strong>RestoBot</strong> <em>AI</em><small className="public-brand-caption"> · descubre y pide</small></span>
      </Link>
      <button className="public-nav-toggle" type="button" aria-expanded={open}
        aria-label={t(open ? "Cerrar navegación" : "Abrir navegación")}
        aria-controls="public-navigation" onClick={() => setOpen(!open)}>
        {t(open ? "Cerrar" : "Menú")} <span aria-hidden="true">{open ? "×" : "☰"}</span>
      </button>
      <nav id="public-navigation" className={open ? "is-open" : ""} aria-label={t("Navegación de clientes")}
        onClick={() => setOpen(false)}>
        <Link to="/">{t("Inicio")}</Link>
        <Link to="/explorar">{t("Restaurantes")}</Link>
        <Link to="/explorar?vista=menu">{t("Menú")}</Link>
        <Link to="/explorar?vista=cart">{t("Carrito")}{cartCount != null ? ` (${cartCount})` : ""}</Link>
        <Link to="/pedido">{t("Mis pedidos")}</Link>
        <Link to="/politica-tratamiento-datos">{t("Privacidad")}</Link>
        <Link to="/explorar?vista=chat">{t("Asistente")}</Link>
        <Link className="public-admin-link" to="/login">{t("Soy restaurante")}</Link>
      </nav>
      <PreferenceControls compact />
    </header>
  );
}
