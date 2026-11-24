import { t, usePreferences } from "../preferences.js";

export default function PreferenceControls({ compact = false }) {
  const { language, theme, setLanguage, setTheme } = usePreferences();

  return (
    <div className={`preference-controls ${compact ? "compact" : ""}`} aria-label={t("Preferencias de idioma y tema")}>
      <button
        type="button"
        className="language-button"
        aria-label={language === "es" ? "Cambiar a inglés" : "Switch to Spanish"}
        onClick={() => setLanguage(language === "es" ? "en" : "es")}
      >
        {language === "es" ? "ES" : "EN"}
      </button>
      <button
        type="button"
        className="theme-button"
        aria-label={t(theme === "light" ? "Activar modo oscuro" : "Activar modo claro")}
        onClick={() => setTheme(theme === "light" ? "dark" : "light")}
      >
        {theme === "light" ? "☾" : "☀"}
      </button>
    </div>
  );
}
