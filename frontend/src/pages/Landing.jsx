import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import LoginPage from "./Login.jsx";
import { registerRestaurant } from "../api.js";
import { supabaseAuthError } from "../auth.js";
import { supabase } from "../supabase.js";
import { t, usePreferences } from "../preferences.js";

const plans = [
  { name: "Esencial", price: "39", text: "Para empezar a vender sin complicaciones.", items: ["Catálogo digital", "Pedidos desde canales digitales", "Panel de pedidos"] },
  { name: "Crecimiento", price: "69", text: "Automatiza la operación de tu restaurante.", items: ["Todo lo de Esencial", "Asistente IA 24/7", "Métricas y atención humana"], featured: true },
  { name: "Multi-sucursal", price: "119", text: "Controla varios locales desde un solo lugar.", items: ["Todo lo de Crecimiento", "Hasta 5 sucursales", "Soporte prioritario"] },
];

export default function LandingPage({ onLogin, initialView = "landing" }) {
  usePreferences();
  const navigate = useNavigate();
  const view = initialView;
  const setView = (nextView) => navigate(nextView === "login" ? "/login" : "/crear-restaurante");
  useEffect(() => {
    if (initialView === "landing" && window.location.pathname === "/planes") {
      window.setTimeout(() => {
        document.getElementById("planes")?.scrollIntoView({ behavior: "smooth" });
      }, 50);
    }
  }, [initialView]);
  if (view === "login") return <LoginPage onLogin={onLogin} onBack={() => navigate("/")} />;
  if (view === "setup") return <Setup onBack={() => navigate("/planes")} />;
  return (
    <div className="marketing-page">
      <header className="marketing-nav">
        <nav><a href="#como-funciona">{t("Cómo funciona")}</a><a href="#planes">{t("Planes")}</a><a href="#confianza">{t("Por qué RestoBot AI")}</a></nav>
        <div className="marketing-nav-actions"><Link className="marketing-login-link" to="/login">{t("Iniciar sesión")}</Link><button className="primary-button nav-cta" onClick={() => setView("setup")}>{t("Crear cuenta")} <span>→</span></button></div>
      </header>
      <main>
        <section className="hero-section">
          <div className="hero-copy"><div className="eyebrow"><span className="eyebrow-dot" /> {t("La nueva forma de operar tu restaurante")}</div><h1>{t("Tu restaurante,")}<br /><span>{t("siempre listo.")}</span></h1><p className="hero-lead">{t("RestoBot AI conecta tus pedidos, tu menú y tu equipo en un solo lugar. Vende más, responde rápido y deja que la tecnología haga lo pesado.")}</p><div className="hero-actions"><button className="primary-button large" onClick={() => setView("setup")}>{t("Crear mi restaurante")} <span>→</span></button><a className="play-link" href="#como-funciona"><span className="play-icon">▷</span> {t("Mira cómo funciona")}</a></div><div className="hero-proof"><span className="avatar-stack"><i>🌮</i><i>🍜</i><i>🍕</i><i>🥗</i></span><span>{t("Más de")} <strong>{t("240 restaurantes")}</strong> {t("ya están creciendo con RestoBot AI")}</span></div></div>
          <div className="hero-visual"><div className="visual-glow" /><div className="dashboard-preview"><div className="preview-topbar"><span className="mini-brand">✦ RestoBot AI</span><span className="preview-status"><i /> {t("Todo en orden")}</span><span>•••</span></div><div className="preview-body"><div className="preview-welcome"><small>{t("MIÉRCOLES, 24 DE SEPTIEMBRE")}</small><h3>{t("Buenos días, Camila 👋")}</h3><p>{t("Esto es lo que está pasando hoy en")} <b>La Esquina</b>.</p></div><div className="preview-metrics"><Metric value="24" label={t("Pedidos hoy")} trend="+12%" icon="◎" /><Metric value="$1,248" label={t("Ventas del día")} trend="+8%" icon="$" /><Metric value="18 min" label={t("Tiempo promedio")} trend="−4 min" icon="◷" /></div><div className="preview-grid"><div className="preview-card chart-card"><div className="card-heading"><b>{t("Ventas de la semana")}</b><span>{t("Esta semana⌄")}</span></div><div className="fake-chart"><i /><i /><i /><i /><i /><i /><i /></div><div className="chart-days"><span>{t("Lun")}</span><span>{t("Mar")}</span><span>{t("Mié")}</span><span>{t("Jue")}</span><span>{t("Vie")}</span><span>{t("Sáb")}</span><span>{t("Dom")}</span></div></div><div className="preview-card order-card"><div className="card-heading"><b>{t("Pedidos recientes")}</b><span>{t("Ver todos →")}</span></div><Order icon="🍔" id="#1048" type="Para llevar" price="$24.50" /><Order icon="🌮" id="#1047" type="Domicilio" price="$42.00" /><Order icon="🍰" id="#1046" type="En mesa" price="$18.75" /></div></div></div></div><div className="floating-note note-orders"><span>⚡</span><div><b>{t("Pedido recibido")}</b><small>{t("Canal digital · Ahora")}</small></div></div><div className="floating-note note-growth"><span>↗</span><div><b>{t("+32% ventas")}</b><small>{t("comparado con agosto")}</small></div></div></div>
        </section>
        <section className="trust-band"><div><span className="trust-dot"/> {t("Una sola plataforma para cada momento de tu operación")}</div><div className="trust-stats"><span><b>24/7</b><small>{t("Atención automatizada")}</small></span><span><b>1 lugar</b><small>{t("Toda tu operación")}</small></span><span><b>100%</b><small>{t("Control de tu negocio")}</small></span></div></section>
        <section className="logo-strip" id="confianza"><span>{t("HECHO PARA EQUIPOS QUE AMAN")}</span><b>La Esquina</b><b>casa maíz</b><b>BRASA</b><b>Buen provecho</b><b>miga</b></section>
        <section className="feature-section" id="como-funciona"><div className="section-intro"><div className="eyebrow">{t("UNA PLATAFORMA, TODO TU RESTAURANTE")}</div><h2>{t("Menos pendientes.")}<br /><span>{t("Más platos servidos.")}</span></h2><p>{t("Todo lo que necesitas para que tu negocio funcione como reloj, incluso en hora pico.")}</p></div><div className="feature-grid"><Feature icon="⌁" title={t("Pedidos sin perder ninguno")} text={t("Recibe y organiza cada pedido desde tus canales digitales.")} color="orange" /><Feature icon="▦" title={t("Tu menú, siempre actualizado")} text={t("Edita productos, precios y disponibilidad en segundos.")} color="green" /><Feature icon="◉" title={t("Un equipo en sintonía")} text={t("Todos saben qué preparar, qué entregar y qué sigue.")} color="blue" /></div></section>
        <section className="steps-section"><div className="steps-heading"><div className="eyebrow">{t("EMPIEZA EN MINUTOS")}</div><h2>{t("De la idea a tu primer pedido")}<br /><span>{t("en tres pasos.")}</span></h2><button className="primary-button" onClick={() => setView("setup")}>{t("Quiero empezar")} <span>→</span></button></div><div className="steps-list"><Step n="01" title={t("Crea tu cuenta")} text={t("Registra tu restaurante y elige el plan que mejor se adapte a ti.")} /><Step n="02" title={t("Arma tu menú")} text={t("Agrega tus productos, fotos y precios. Nosotros hacemos el resto.")} /><Step n="03" title={t("Empieza a vender")} text={t("Comparte tu enlace y recibe pedidos desde el primer día.")} /></div></section>
        <section className="plans-section" id="planes"><div className="section-intro centered"><div className="eyebrow">{t("PLANES TRANSPARENTES")}</div><h2>{t("Crece a tu ritmo.")}</h2><p>{t("Sin contratos largos. Empieza con una demo y cambia de plan cuando lo necesites.")}</p></div><div className="plans-grid">{plans.map((plan) => <Plan key={plan.name} plan={plan} onSelect={() => setView("setup")} />)}</div></section>
        <section className="closing-section"><div><span className="closing-icon">✦</span><h2>{t("Tu próximo cliente")}<br />{t("ya está esperando.")}</h2><p>{t("Haz que encontrarte, pedirte y volver sea la parte más fácil.")}</p><button className="primary-button light" onClick={() => setView("setup")}>{t("Crear mi restaurante")} <span>→</span></button></div><span className="closing-doodle">✳</span></section>
      </main>
      <footer className="marketing-footer"><span>{t("© 2026 RestoBot AI · Hecho para restaurantes con ganas de crecer")}</span><span><Link to="/politica-tratamiento-datos">Política de tratamiento de datos</Link></span><span>{t("Supabase · Vercel · Seguro por diseño")}</span></footer>
    </div>
  );
}

function Metric({ icon, value, label, trend }) { return <div className="metric"><span className="metric-icon">{icon}</span><span className="metric-value">{value}</span><small>{label}</small><em>{trend}</em></div>; }
function Order({ icon, id, type, price }) { return <div className="fake-order"><span className="order-icon">{icon}</span><span><b>{id} · {t(type)}</b><small>{t("Hace unos minutos")}</small></span><strong>{price}</strong></div>; }
function Feature({ icon, title, text, color }) { return <article className={`feature-card ${color}`}><span className="feature-icon">{icon}</span><h3>{title}</h3><p>{text}</p><span className="feature-arrow">↗</span></article>; }
function Step({ n, title, text }) { return <div className="step"><span className="step-number">{n}</span><div><h3>{title}</h3><p>{text}</p></div><span className="step-check">✓</span></div>; }
function Plan({ plan, onSelect }) { return <article className={`plan-card ${plan.featured ? "featured" : ""}`}>{plan.featured && <span className="popular-tag">{t("MÁS ELEGIDO")}</span>}<span className="plan-icon">{plan.featured ? "✹" : "✦"}</span><h3>{t(plan.name)}</h3><p>{t(plan.text)}</p><div className="plan-price"><b>${plan.price}</b><span>{t("/ mes")}</span></div><ul>{plan.items.map((item) => <li key={item}>✓ <span>{t(item)}</span></li>)}</ul><button className={plan.featured ? "primary-button" : "secondary-button"} onClick={onSelect}>{t("Elegir")} {t(plan.name)} <span>→</span></button></article>; }

function Setup({ onBack }) {
  const [step, setStep] = useState(1); const [done, setDone] = useState(false); const [loading, setLoading] = useState(false); const [error, setError] = useState(null); const [form, setForm] = useState({ restaurant: "", owner: "", email: "", password: "" });
  const [showPassword, setShowPassword] = useState(false); const [acceptedPolicy, setAcceptedPolicy] = useState(false); const [policyOpen, setPolicyOpen] = useState(false);
  const update = (key) => (event) => setForm({ ...form, [key]: event.target.value });
  const createSpace = async () => {
    setLoading(true);
    setError(null);
    try {
      const { data, error: signUpError } = await supabase.auth.signUp({
        email: form.email.trim().toLowerCase(),
        password: form.password,
        options: {
          data: {
            full_name: form.owner.trim(),
            restaurant_name: form.restaurant.trim(),
            business_type: "Restaurante casual",
            plan: "Crecimiento",
            accepted_policy: acceptedPolicy,
            policy_version: "1.0",
            policy_accepted_at: new Date().toISOString(),
          },
        },
      });
      if (signUpError) throw supabaseAuthError(signUpError);
      if (!data.session) {
        throw new Error(t("Revisa tu correo para confirmar la cuenta antes de continuar."));
      }
      await registerRestaurant(
        {
          restaurant: form.restaurant,
          owner: form.owner,
          email: form.email,
          business_type: "Restaurante casual",
          plan: "Crecimiento",
          accepted_policy: acceptedPolicy,
          policy_version: "1.0",
        },
        data.session.access_token
      );
      setDone(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };
  if (done) return <div className="onboarding-screen"><div className="success-card"><span className="success-mark">✓</span><div className="eyebrow">{t("¡TODO LISTO!")}</div><h1>{t("Tu espacio está")}<br /><span>{t("casi preparado.")}</span></h1><p>{t("Hemos creado la configuración de")} <strong>{form.restaurant || t("Tu restaurante")}</strong>{t(". En la versión conectada con Supabase recibirás tus credenciales de administrador en")} <strong>{form.email}</strong>.</p><button className="primary-button" onClick={onBack}>{t("Volver al inicio")} <span>→</span></button></div></div>;
  return <div className="onboarding-screen"><button className="back-link" onClick={onBack}>{t("← Volver al inicio")}</button><div className="onboarding-layout"><div className="onboarding-aside"><span className="brand-symbol">✦</span><div className="onboarding-brand">RestoBot <em>AI</em></div><h1>{t("Tu restaurante,")}<br /><span>{t("tu espacio.")}</span></h1><p>{t("Configúralo en menos de 3 minutos y empieza a recibir pedidos.")}</p><div className="onboarding-steps"><span className={step >= 1 ? "current" : ""}>01 <b>{t("Tu restaurante")}</b></span><span className={step >= 2 ? "current" : ""}>02 <b>{t("Tu equipo")}</b></span><span className={step >= 3 ? "current" : ""}>03 <b>{t("Confirmación")}</b></span></div></div><div className="onboarding-form"><div className="form-progress"><span style={{ width: `${step * 33.33}%` }} /></div>{error && <p className="login-error">{error}</p>}{step === 1 && <><div className="eyebrow">{t("PASO 1 DE 3")}</div><h2>{t("Cuéntanos sobre tu restaurante")}</h2><p className="form-intro">{t("Esto ayudará a personalizar tu panel y tu menú.")}</p><label>{t("Nombre del restaurante")}<input autoFocus name="restaurant" autoComplete="organization" value={form.restaurant} onChange={update("restaurant")} placeholder={t("Ej. La Esquina")} /></label><label>{t("¿Qué tipo de restaurante es?")}<select><option value="Restaurante casual">{t("Restaurante casual")}</option><option value="Cafetería">{t("Cafetería")}</option><option value="Comida rápida">{t("Comida rápida")}</option><option value="Bar o gastrobar">{t("Bar o gastrobar")}</option></select></label><button className="primary-button form-next" disabled={!form.restaurant} onClick={() => setStep(2)}>{t("Continuar")} <span>→</span></button></>}{step === 2 && <><div className="eyebrow">{t("PASO 2 DE 3")}</div><h2>{t("Crea tu acceso de administrador")}</h2><p className="form-intro">{t("Serás la persona encargada de configurar productos y revisar pedidos.")}</p><label>{t("Tu nombre")}<input autoFocus name="name" autoComplete="name" value={form.owner} onChange={update("owner")} placeholder={t("Ej. Camila Rodríguez")} /></label><label>{t("Correo de trabajo")}<input type="email" name="email" autoComplete="email" value={form.email} onChange={update("email")} placeholder="tu@restaurante.com" /></label><label>{t("Contraseña")}<span className="password-field"><input type={showPassword ? "text" : "password"} name="new-password" autoComplete="new-password" value={form.password} onChange={update("password")} placeholder={t("Mínimo 8 caracteres")} /><button type="button" className="password-toggle" onClick={() => setShowPassword((visible) => !visible)} aria-label={t(showPassword ? "Ocultar contraseña" : "Mostrar contraseña")}>{t(showPassword ? "Ocultar" : "Ver")}</button></span></label><div className="form-row"><button className="secondary-button" onClick={() => setStep(1)}>{t("Atrás")}</button><button className="primary-button form-next" disabled={!form.owner || !form.email || form.password.length < 8} onClick={() => setStep(3)}>{t("Continuar")} <span>→</span></button></div></>}{step === 3 && <><div className="eyebrow">{t("PASO 3 DE 3")}</div><h2>{t("Elige cómo empezar")}</h2><p className="form-intro">{t("Prueba RestoBot AI durante 14 días. No te pediremos tarjeta.")}</p><div className="checkout-plan"><span>✹</span><div><b>{t("Crecimiento")}</b><small>{t("Todo lo que necesitas para comenzar")}</small></div><strong>$69 <small>{t("/ mes")}</small></strong></div><div className="demo-payment"><span>▣</span><div><b>{t("Pasarela de pago demo")}</b><small>{t("En producción conectarás Stripe o Wompi.")}</small></div><span className="demo-badge">DEMO</span></div><div className="policy-consent"><button type="button" className="policy-read-button" onClick={() => setPolicyOpen(true)}>Leer política de tratamiento de datos <span aria-hidden="true">↗</span></button><label className="check-label"><input type="checkbox" checked={acceptedPolicy} onChange={(event) => setAcceptedPolicy(event.target.checked)} /> <span>He leído y autorizo el tratamiento de mis datos personales conforme a la <button type="button" className="policy-inline-button" onClick={() => setPolicyOpen(true)}>Política de tratamiento de datos personales</button>.</span></label><p className="policy-required-note">Debes leer la política y marcar esta casilla para poder crear tu cuenta.</p></div>{policyOpen && <div className="policy-modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setPolicyOpen(false); }}><section className="policy-modal" role="dialog" aria-modal="true" aria-labelledby="policy-modal-title"><header className="policy-modal-header"><div><span className="eyebrow">INFORMACIÓN LEGAL</span><h3 id="policy-modal-title">Política de tratamiento de datos personales</h3></div><button type="button" className="policy-modal-close" onClick={() => setPolicyOpen(false)} aria-label="Cerrar política">×</button></header><iframe title="Política de tratamiento de datos personales" src="/politica-tratamiento-datos" className="policy-modal-frame" /></section></div>}<div className="form-row"><button className="secondary-button" onClick={() => setStep(2)}>{t("Atrás")}</button><button className="primary-button form-next" disabled={loading || !acceptedPolicy} onClick={createSpace}>{t(loading ? "Creando..." : "Crear mi espacio")} <span>{loading ? "..." : "✓"}</span></button></div></>}</div></div></div>;
}
