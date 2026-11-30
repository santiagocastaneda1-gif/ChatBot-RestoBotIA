import { t } from "../preferences.js";
import { useEffect, useRef, useState } from "react";
import { supabase } from "../supabase.js";
import { getSession } from "../auth.js";
import { updateRestaurantSettings } from "../api.js";

const MAX_SIZE = 2 * 1024 * 1024;
const ALLOWED_TYPES = ["image/png", "image/jpeg"];

export default function RestaurantSettingsPage() {
  const session = getSession();
  const fileInput = useRef(null);
  const [isActive, setIsActive] = useState(Boolean(session?.isActive));
  const [description, setDescription] = useState(session?.description || "");
  const [logoUrl, setLogoUrl] = useState(session?.logoUrl || "");
  const [previewUrl, setPreviewUrl] = useState(session?.logoUrl || "");
  const [selectedFile, setSelectedFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);

  useEffect(() => () => {
    if (previewUrl && previewUrl.startsWith("blob:")) URL.revokeObjectURL(previewUrl);
  }, [previewUrl]);

  const selectFile = (event) => {
    const file = event.target.files?.[0];
    setSaved(false);
    setError("");
    if (!file) return;
    if (!ALLOWED_TYPES.includes(file.type)) {
      setError(t("Selecciona una imagen PNG, JPG o JPEG."));
      event.target.value = "";
      return;
    }
    if (file.size > MAX_SIZE) {
      setError(t("El logo no debe superar 2 MB."));
      event.target.value = "";
      return;
    }
    if (previewUrl && previewUrl.startsWith("blob:")) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  };

  const save = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError("");
    setSaved(false);
    try {
      let nextLogoUrl = logoUrl;
      if (selectedFile) {
        const extension = selectedFile.type === "image/png" ? "png" : "jpg";
        const path = `${session.restaurantId}/logo.${extension}`;
        const { error: uploadError } = await supabase.storage
          .from("restaurant-assets")
          .upload(path, selectedFile, {
            cacheControl: "3600",
            upsert: true,
            contentType: selectedFile.type,
          });
        if (uploadError) throw new Error(uploadError.message);
        const { data } = supabase.storage
          .from("restaurant-assets")
          .getPublicUrl(path);
        nextLogoUrl = `${data.publicUrl}?t=${Date.now()}`;
      }

      const settings = await updateRestaurantSettings({
        is_active: isActive,
        description: description.trim() || null,
        logo_url: nextLogoUrl || null,
      });
      setLogoUrl(settings.logo_url || "");
      setPreviewUrl(settings.logo_url || "");
      setSelectedFile(null);

      const updatedSession = {
        ...session,
        isActive: settings.is_active,
        description: settings.description,
        logoUrl: settings.logo_url,
      };
      localStorage.setItem("restobot_session", JSON.stringify(updatedSession));
      setSaved(true);
    } catch (err) {
      setError(err.message || t("No se pudo guardar la configuración."));
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="restaurant-settings">
      <div className="section-heading">
        <div className="eyebrow">{t("IDENTIDAD Y VISIBILIDAD")}</div>
        <h2>{t("Mi restaurante")}</h2>
        <p>{t("Personaliza la información que ven tus clientes.")}</p>
      </div>

      <form className="settings-layout" onSubmit={save}>
        <aside className="logo-settings-card">
          <h3>{t("Logo del restaurante")}</h3>
          <p>{t("PNG, JPG o JPEG. Máximo 2 MB.")}</p>
          <div className="logo-preview">
            {previewUrl ? (
              <><img src={previewUrl} alt={`Vista previa de ${session?.restaurantName}`} onError={(event) => { event.currentTarget.hidden = true; event.currentTarget.nextElementSibling?.removeAttribute("hidden"); }} />
              <span className="image-fallback" hidden>✦</span></>
            ) : (
              <span aria-label={t("Logo predeterminado")}>✦</span>
            )}
          </div>
          <input
            ref={fileInput}
            type="file"
            accept="image/png,image/jpeg,.jpg,.jpeg"
            onChange={selectFile}
            hidden
          />
          <button
            type="button"
            className="secondary-button"
            onClick={() => fileInput.current?.click()}
          >
            {t(previewUrl ? "Reemplazar logo" : "Cargar logo")}
          </button>
        </aside>

        <div className="restaurant-settings-form">
          {error && <p className="public-error-inline">{error}</p>}
          {saved && <p className="settings-success">{t("Cambios guardados correctamente.")}</p>}
          <label className="settings-field">
            {t("Nombre")}
            <input value={session?.restaurantName || ""} disabled />
          </label>
          <label className="settings-field">
            {t("Descripción")}
            <textarea
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              maxLength={500}
              placeholder={t("Describe tu restaurante para los clientes")}
            />
          </label>
          <label className="visibility-toggle">
            <span>
              <strong>{t("Restaurante visible")}</strong>
              <small>{t("Permite que el establecimiento aparezca en el catálogo público.")}</small>
            </span>
            <input
              type="checkbox"
              checked={isActive}
              onChange={(event) => setIsActive(event.target.checked)}
            />
          </label>
          <button type="submit" className="primary-button" disabled={loading}>
            {t(loading ? "Guardando..." : "Guardar cambios")}
          </button>
        </div>
      </form>
    </section>
  );
}
