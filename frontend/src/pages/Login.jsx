import { useState } from "react";
import { login } from "../auth.js";

export default function LoginPage({ onLogin, onBack }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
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
      {onBack && <button className="back-link login-back" onClick={onBack}>← Volver a RestoBot IA</button>}
      <div className="login-brand">
        <span className="login-brand-mark">✦</span>
        <div className="login-brand-name"><strong>RestoBot</strong> <em>IA</em></div>
        <h1>Tu restaurante,<br /><span>siempre listo.</span></h1>
        <p>Pedidos, menú y equipo conectados en un solo lugar. Vuelve a tomar el control de tu operación.</p>
        <div className="login-benefits"><span>✓ Pedidos organizados</span><span>✓ Menú siempre actualizado</span><span>✓ Atención inteligente 24/7</span></div>
      </div>

      <div className="login-panel">
        <form onSubmit={handleSubmit} className="login-form">
          <div className="login-form-brand"><span>✦</span><strong>RestoBot <em>IA</em></strong></div>
          <h2>Bienvenido de vuelta</h2>
          <p className="login-intro">Ingresa a tu espacio de restaurante.</p>
          <label>
            Correo o usuario
            <input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoFocus
              required
            />
          </label>
          <label>
            Contraseña
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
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
