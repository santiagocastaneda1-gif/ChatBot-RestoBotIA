import PreferenceControls from "../components/PreferenceControls.jsx";
import { t, usePreferences } from "../preferences.js";

export default function ExperienceChooserPage() {
  usePreferences();
  const go = (path) => {
    window.location.assign(path);
  };

  return (
    <main className="experience-chooser">
      <div className="global-preferences"><PreferenceControls /></div>
      <section className="chooser-copy">
        <span className="brand-symbol">✦</span>
        <div className="eyebrow">{t("welcome")}</div>
        <h1>{t("choose")}</h1>
        <p>Descubre restaurantes locales o administra el tuyo desde un solo espacio.</p>
      </section>
      <section className="chooser-options" aria-label="Elegir experiencia">
        <button className="experience-card customer" onClick={() => go("/explorar")}>
          <span className="experience-icon">⌕</span>
          <div>
            <small>{t("publicExperience")}</small>
            <h2>{t("customer")}</h2>
            <p>{t("customerText")}</p>
          </div>
          <span className="experience-arrow">→</span>
        </button>
        <button className="experience-card restaurant" onClick={() => go("/planes")}>
          <span className="experience-icon">▦</span>
          <div>
            <small>{t("restaurantSpace")}</small>
            <h2>{t("restaurant")}</h2>
            <p>{t("restaurantText")}</p>
          </div>
          <span className="experience-arrow">→</span>
        </button>
      </section>
    </main>
  );
}
