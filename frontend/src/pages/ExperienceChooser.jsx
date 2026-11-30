import { Link, useNavigate } from "react-router-dom";
import { t, usePreferences } from "../preferences.js";

export default function ExperienceChooserPage() {
  usePreferences();
  const go = useNavigate();

  return (
    <main className="experience-chooser">
      <header className="chooser-header">
        <button className="chooser-brand" type="button" onClick={() => go("/")}>
          <span className="chooser-brand-mark">✦</span>
          <span>RestoBot <em>AI</em></span>
        </button>
        <span className="chooser-header-note">{t("Todo lo que necesitas, en un solo lugar.")}</span>
      </header>

      <section className="chooser-intro">
        <span className="chooser-kicker"><i /> {t("BIENVENIDO A RESTOBOT AI")}</span>
        <h1>{t("¿Cómo quieres")} <span>entrar hoy?</span></h1>
        <p>{t("Elige tu experiencia y nosotros nos encargamos del resto.")}</p>
      </section>

      <section className="chooser-options" aria-label={t("Elegir experiencia")}>
        <button className="experience-card customer" type="button" onClick={() => go("/explorar")}>
          <span className="experience-card-visual customer-visual" aria-hidden="true">
            <span className="visual-orbit orbit-one" />
            <span className="visual-orbit orbit-two" />
            <span className="visual-food food-main">🍜</span>
            <span className="visual-food food-small food-left">🥑</span>
            <span className="visual-food food-small food-right">🍓</span>
            <span className="visual-label">{t("BUEN SABOR, A UN CLIC")}</span>
          </span>
          <span className="experience-card-content">
            <span className="experience-card-eyebrow">{t("PARA QUIENES QUIEREN DISFRUTAR")}</span>
            <strong>{t("Quiero pedir")}</strong>
            <span className="experience-card-description">{t("Explora restaurantes, descubre sus menús y pide tus platos favoritos sin complicaciones.")}</span>
            <span className="experience-card-action">{t("Explorar restaurantes")} <b>↗</b></span>
          </span>
        </button>

        <button className="experience-card restaurant" type="button" onClick={() => go("/planes")}>
          <span className="experience-card-visual restaurant-visual" aria-hidden="true">
            <span className="visual-orbit orbit-one" />
            <span className="visual-orbit orbit-two" />
            <span className="visual-window">
              <span className="window-top"><i /><i /><i /></span>
              <span className="window-chart"><i /><i /><i /><i /><i /></span>
              <span className="window-lines"><i /><i /><i /></span>
            </span>
            <span className="visual-food restaurant-stamp">✦</span>
            <span className="visual-label">{t("TU NEGOCIO, EN CONTROL")}</span>
          </span>
          <span className="experience-card-content">
            <span className="experience-card-eyebrow">{t("PARA RESTAURANTES Y SUS EQUIPOS")}</span>
            <strong>{t("Tengo un restaurante")}</strong>
            <span className="experience-card-description">{t("Administra tu menú, organiza pedidos y mejora la atención desde un solo panel.")}</span>
            <span className="experience-card-action">{t("Conocer RestoBot AI")} <b>↗</b></span>
          </span>
        </button>
      </section>

      <footer className="chooser-footer">
        <span>© 2026 RestoBot AI</span>
        <Link to="/politica-tratamiento-datos">Política de tratamiento de datos</Link>
        <span>{t("Una mejor experiencia empieza aquí.")}</span>
        <span><i /> {t("Simple · Cercano · Inteligente")}</span>
      </footer>
    </main>
  );
}
