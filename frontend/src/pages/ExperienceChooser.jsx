import { Link, useNavigate } from "react-router-dom";
import { t, usePreferences } from "../preferences.js";
import PreferenceControls from "../components/PreferenceControls.jsx";

export default function ExperienceChooserPage() {
  usePreferences();
  const go = useNavigate();

  return (
    <main className="experience-chooser experience-portal">
      <header className="portal-nav">
        <Link className="portal-brand" to="/" aria-label="RestoBot AI inicio">
          <span className="portal-brand-mark">r</span>
          <span>restobot<span className="portal-brand-ai">.ai</span><small>FOOD, MADE SIMPLE</small></span>
        </Link>
        <div className="portal-nav-right"><span className="portal-nav-caption">{t("Una plataforma para cada experiencia")}</span><PreferenceControls compact /></div>
      </header>

      <section className="portal-hero">
        <div className="portal-copy">
          <div className="portal-eyebrow"><i /> {t("TODO EL SABOR. CERO COMPLICACIONES.")}</div>
          <h1>{t("El siguiente capítulo de tu") } <em>{t("experiencia gastronómica.")}</em></h1>
          <p>{t("Descubre lugares que te encantarán o lleva tu restaurante al siguiente nivel. Todo empieza aquí.")}</p>
          <div className="portal-trust"><span className="portal-trust-avatars"><i>🍜</i><i>🥑</i><i>🍕</i></span><span><strong>{t("Una experiencia más simple")}</strong><small>{t("Para quienes disfrutan y quienes hacen posible cada plato.")}</small></span></div>
        </div>
        <div className="portal-art" aria-hidden="true">
          <div className="portal-art-orbit orbit-one"/><div className="portal-art-orbit orbit-two"/>
          <div className="portal-food food-main">🍲</div><div className="portal-food food-small food-one">🥐</div><div className="portal-food food-small food-two">🍓</div>
          <div className="portal-art-note"><span>✦</span><div><b>{t("Hecho para disfrutar")}</b><small>{t("Cada pedido, una buena experiencia")}</small></div></div>
          <span className="portal-art-spark spark-one">✳</span><span className="portal-art-spark spark-two">✦</span>
        </div>
      </section>

      <section className="portal-choices">
        <div className="portal-section-heading"><div><span>{t("ELIGE TU CAMINO")}</span><h2>{t("¿Qué te trae por aquí?")}</h2></div><p>{t("Puedes cambiar de experiencia cuando quieras.")}</p></div>
        <div className="portal-choice-grid">
          <button className="portal-choice portal-choice-customer" onClick={() => go("/explorar")}>
            <span className="portal-choice-index">01 / PARA DISFRUTAR</span><span className="portal-choice-icon">⌕</span>
            <span className="portal-choice-content"><strong>{t("Quiero pedir")}</strong><small>{t("Explora restaurantes, descubre nuevos sabores y recibe tus favoritos.")}</small></span>
            <span className="portal-choice-action">{t("Explorar restaurantes")} <b>↗</b></span>
          </button>
          <button className="portal-choice portal-choice-business" onClick={() => go("/planes")}>
            <span className="portal-choice-index">02 / PARA CRECER</span><span className="portal-choice-icon">↗</span>
            <span className="portal-choice-content"><strong>{t("Tengo un restaurante")}</strong><small>{t("Organiza tus pedidos, administra tu menú y conecta con tus clientes.")}</small></span>
            <span className="portal-choice-action">{t("Conocer la plataforma")} <b>↗</b></span>
          </button>
        </div>
      </section>
      <footer className="portal-footer"><span>© 2026 RestoBot AI</span><span>{t("Tecnología que conecta buenos momentos.")}</span><span>MADE WITH CARE <b>✳</b></span></footer>
    </main>
  );
}
