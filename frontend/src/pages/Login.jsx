import { useState } from "react";
import { login } from "../auth.js";
import PreferenceControls from "../components/PreferenceControls.jsx";
import { usePreferences } from "../preferences.js";

export default function LoginPage({ onLogin, onBack }) {
  usePreferences();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const session = await login(username, password);
      onLogin(session);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-screen">
      <div className="global-preferences"><PreferenceControls /></div>
      {onBack && (
        <button className="back-link login-back" onClick={onBack}>← Volver a RestoBot AI</button>
      )}
      <div className="login-brand">
        <span className="login-brand-mark">✦</span>
        <div className="login-brand-name"><strong>RestoBot</strong> <em>IA</em></div>
        <h1>Tu restaurante,<br /><span>siempre listo.</span></h1>
        <p>Pedidos, menú y equipo conectados en un solo lugar. Vuelve a tomar el control de tu operación.</p>
        <div className="login-benefits"><span>✓ Pedidos organizados</span><span>✓ Menú siempre actualizado</span><span>✓ Atención inteligente 24/7</span></div>
      </div>

      <div className="login-panel">
        <form onSubmit={handleSubmit} className="login-form" autoComplete="on">
          <div className="login-form-brand"><span>✦</span><strong>RestoBot <em>IA</em></strong></div>
          <h2>Bienvenido de vuelta</h2>
          <p className="login-intro">Ingresa a tu espacio de restaurante.</p>
          <label>
            Correo o usuario
            <input
              type="email"
              name="email"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              inputMode="email"
              autoFocus
              required
            />
          </label>
          <label>
            Contraseña
            <span className="password-field">
              <input
                type={showPassword ? "text" : "password"}
                name="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
                required
              />
              <button
                type="button"
                className="password-toggle"
                onClick={() => setShowPassword((visible) => !visible)}
                aria-label={showPassword ? "Ocultar contraseña" : "Mostrar contraseña"}
                aria-pressed={showPassword}
              >
                {showPassword ? "Ocultar" : "Ver"}
              </button>
            </span>
          </label>
          {error && <p className="login-error">{error}</p>}
          <button type="submit" disabled={loading}>
            {loading ? "Entrando..." : "Entrar"}
          </button>
        </form>
      </div>
    </div>
  );
}
