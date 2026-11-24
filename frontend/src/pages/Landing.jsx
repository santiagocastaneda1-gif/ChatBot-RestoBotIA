import { useEffect, useState } from "react";
import LoginPage from "./Login.jsx";
import { registerRestaurant } from "../api.js";
import { supabaseAuthError } from "../auth.js";
import { supabase } from "../supabase.js";
import PreferenceControls from "../components/PreferenceControls.jsx";
import { usePreferences } from "../preferences.js";

const plans = [
  { name: "Esencial", price: "39", text: "Para empezar a vender sin complicaciones.", items: ["Catálogo digital", "Pedidos por WhatsApp", "Panel de pedidos"] },
  { name: "Crecimiento", price: "69", text: "Automatiza la operación de tu restaurante.", items: ["Todo lo de Esencial", "Asistente IA 24/7", "Métricas y atención humana"], featured: true },
  { name: "Multi-sucursal", price: "119", text: "Controla varios locales desde un solo lugar.", items: ["Todo lo de Crecimiento", "Hasta 5 sucursales", "Soporte prioritario"] },
];

export default function LandingPage({ onLogin, initialView = "landing" }) {
  usePreferences();
  const [view, setView] = useState(initialView);
  useEffect(() => {
    if (initialView === "landing" && window.location.pathname === "/planes") {
      window.setTimeout(() => {
        document.getElementById("planes")?.scrollIntoView({ behavior: "smooth" });
      }, 50);
    }
  }, [initialView]);
  if (view === "login") return <LoginPage onLogin={onLogin} onBack={() => window.location.assign("/")} />;
  if (view === "setup") return <Setup onBack={() => window.location.assign("/planes")} />;
  return (
    <div className="marketing-page">
      <header className="marketing-nav">
        <button className="back-home-button" onClick={() => window.location.assign("/")}>← Inicio</button>
        <button className="brand-lockup" onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}><span className="brand-symbol">✦</span><span><strong>RestoBot</strong> <em>IA</em></span></button>
        <nav><a href="#como-funciona">Cómo funciona</a><a href="#planes">Planes</a><a href="#confianza">Por qué RestoBot AI</a></nav>
        <button className="text-button" onClick={() => setView("login")}>Ya tengo una cuenta <span>→</span></button>
        <PreferenceControls compact />
      </header>
      <main>
        <section className="hero-section">
          <div className="hero-copy"><div className="eyebrow"><span className="eyebrow-dot" /> La nueva forma de operar tu restaurante</div><h1>Tu restaurante,<br /><span>siempre listo.</span></h1><p className="hero-lead">RestoBot AI conecta tus pedidos, tu menú y tu equipo en un solo lugar. Vende más, responde rápido y deja que la tecnología haga lo pesado.</p><div className="hero-actions"><button className="primary-button large" onClick={() => setView("setup")}>Crear mi restaurante <span>→</span></button><a className="play-link" href="#como-funciona"><span className="play-icon">▷</span> Mira cómo funciona</a></div><div className="hero-proof"><span className="avatar-stack"><i>🌮</i><i>🍜</i><i>🍕</i><i>🥗</i></span><span>Más de <strong>240 restaurantes</strong> ya están creciendo con RestoBot AI</span></div></div>
          <div className="hero-visual"><div className="visual-glow" /><div className="dashboard-preview"><div className="preview-topbar"><span className="mini-brand">✦ RestoBot AI</span><span className="preview-status"><i /> Todo en orden</span><span>•••</span></div><div className="preview-body"><div className="preview-welcome"><small>MIÉRCOLES, 24 DE SEPTIEMBRE</small><h3>Buenos días, Camila 👋</h3><p>Esto es lo que está pasando hoy en <b>La Esquina</b>.</p></div><div className="preview-metrics"><Metric value="24" label="Pedidos hoy" trend="+12%" icon="◎" /><Metric value="$1,248" label="Ventas del día" trend="+8%" icon="$" /><Metric value="18 min" label="Tiempo promedio" trend="−4 min" icon="◷" /></div><div className="preview-grid"><div className="preview-card chart-card"><div className="card-heading"><b>Ventas de la semana</b><span>Esta semana⌄</span></div><div className="fake-chart"><i /><i /><i /><i /><i /><i /><i /></div><div className="chart-days"><span>Lun</span><span>Mar</span><span>Mié</span><span>Jue</span><span>Vie</span><span>Sáb</span><span>Dom</span></div></div><div className="preview-card order-card"><div className="card-heading"><b>Pedidos recientes</b><span>Ver todos →</span></div><Order icon="🍔" id="#1048" type="Para llevar" price="$24.50" /><Order icon="🌮" id="#1047" type="Domicilio" price="$42.00" /><Order icon="🍰" id="#1046" type="En mesa" price="$18.75" /></div></div></div></div><div className="floating-note note-orders"><span>⚡</span><div><b>Pedido recibido</b><small>WhatsApp · Ahora</small></div></div><div className="floating-note note-growth"><span>↗</span><div><b>+32% ventas</b><small>comparado con agosto</small></div></div></div>
        </section>
        <section className="logo-strip" id="confianza"><span>HECHO PARA EQUIPOS QUE AMAN</span><b>La Esquina</b><b>casa maíz</b><b>BRASA</b><b>Buen provecho</b><b>miga</b></section>
        <section className="feature-section" id="como-funciona"><div className="section-intro"><div className="eyebrow">UNA PLATAFORMA, TODO TU RESTAURANTE</div><h2>Menos pendientes.<br /><span>Más platos servidos.</span></h2><p>Todo lo que necesitas para que tu negocio funcione como reloj, incluso en hora pico.</p></div><div className="feature-grid"><Feature icon="⌁" title="Pedidos sin perder ninguno" text="Recibe y organiza cada pedido desde WhatsApp y tu canal digital." color="orange" /><Feature icon="▦" title="Tu menú, siempre actualizado" text="Edita productos, precios y disponibilidad en segundos." color="green" /><Feature icon="◉" title="Un equipo en sintonía" text="Todos saben qué preparar, qué entregar y qué sigue." color="blue" /></div></section>
        <section className="steps-section"><div className="steps-heading"><div className="eyebrow">EMPIEZA EN MINUTOS</div><h2>De la idea a tu primer pedido<br /><span>en tres pasos.</span></h2><button className="primary-button" onClick={() => setView("setup")}>Quiero empezar <span>→</span></button></div><div className="steps-list"><Step n="01" title="Crea tu cuenta" text="Registra tu restaurante y elige el plan que mejor se adapte a ti." /><Step n="02" title="Arma tu menú" text="Agrega tus productos, fotos y precios. Nosotros hacemos el resto." /><Step n="03" title="Empieza a vender" text="Comparte tu enlace y recibe pedidos desde el primer día." /></div></section>
        <section className="plans-section" id="planes"><div className="section-intro centered"><div className="eyebrow">PLANES TRANSPARENTES</div><h2>Crece a tu ritmo.</h2><p>Sin contratos largos. Empieza con una demo y cambia de plan cuando lo necesites.</p></div><div className="plans-grid">{plans.map((plan) => <Plan key={plan.name} plan={plan} onSelect={() => setView("setup")} />)}</div></section>
        <section className="closing-section"><div><span className="closing-icon">✦</span><h2>Tu próximo cliente<br />ya está esperando.</h2><p>Haz que encontrarte, pedirte y volver sea la parte más fácil.</p><button className="primary-button light" onClick={() => setView("setup")}>Crear mi restaurante <span>→</span></button></div><span className="closing-doodle">✳</span></section>
      </main>
      <footer className="marketing-footer"><span className="brand-lockup"><span className="brand-symbol">✦</span><span><strong>RestoBot</strong> <em>AI</em></span></span><span>© 2026 RestoBot AI · Hecho para restaurantes con ganas de crecer</span><span>Supabase · Vercel · Seguro por diseño</span></footer>
    </div>
  );
}

function Metric({ icon, value, label, trend }) { return <div className="metric"><span className="metric-icon">{icon}</span><span className="metric-value">{value}</span><small>{label}</small><em>{trend}</em></div>; }
function Order({ icon, id, type, price }) { return <div className="fake-order"><span className="order-icon">{icon}</span><span><b>{id} · {type}</b><small>Hace unos minutos</small></span><strong>{price}</strong></div>; }
function Feature({ icon, title, text, color }) { return <article className={`feature-card ${color}`}><span className="feature-icon">{icon}</span><h3>{title}</h3><p>{text}</p><span className="feature-arrow">↗</span></article>; }
function Step({ n, title, text }) { return <div className="step"><span className="step-number">{n}</span><div><h3>{title}</h3><p>{text}</p></div><span className="step-check">✓</span></div>; }
function Plan({ plan, onSelect }) { return <article className={`plan-card ${plan.featured ? "featured" : ""}`}>{plan.featured && <span className="popular-tag">MÁS ELEGIDO</span>}<span className="plan-icon">{plan.featured ? "✹" : "✦"}</span><h3>{plan.name}</h3><p>{plan.text}</p><div className="plan-price"><b>${plan.price}</b><span>/ mes</span></div><ul>{plan.items.map((item) => <li key={item}>✓ <span>{item}</span></li>)}</ul><button className={plan.featured ? "primary-button" : "secondary-button"} onClick={onSelect}>Elegir {plan.name} <span>→</span></button></article>; }

function Setup({ onBack }) {
  const [step, setStep] = useState(1); const [done, setDone] = useState(false); const [loading, setLoading] = useState(false); const [error, setError] = useState(null); const [form, setForm] = useState({ restaurant: "", owner: "", email: "", password: "" });
  const [showPassword, setShowPassword] = useState(false);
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
          },
        },
      });
      if (signUpError) throw supabaseAuthError(signUpError);
      if (!data.session) {
        throw new Error("Revisa tu correo para confirmar la cuenta antes de continuar.");
      }
      await registerRestaurant(
        {
          restaurant: form.restaurant,
          owner: form.owner,
          email: form.email,
          business_type: "Restaurante casual",
          plan: "Crecimiento",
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
  if (done) return <div className="onboarding-screen"><div className="success-card"><span className="success-mark">✓</span><div className="eyebrow">¡TODO LISTO!</div><h1>Tu espacio está<br /><span>casi preparado.</span></h1><p>Hemos creado la configuración de <strong>{form.restaurant || "tu restaurante"}</strong>. En la versión conectada con Supabase recibirás tus credenciales de administrador en <strong>{form.email}</strong>.</p><button className="primary-button" onClick={onBack}>Volver al inicio <span>→</span></button></div></div>;
  return <div className="onboarding-screen"><button className="back-link" onClick={onBack}>← Volver al inicio</button><div className="onboarding-layout"><div className="onboarding-aside"><span className="brand-symbol">✦</span><div className="onboarding-brand">RestoBot <em>AI</em></div><h1>Tu restaurante,<br /><span>tu espacio.</span></h1><p>Configúralo en menos de 3 minutos y empieza a recibir pedidos.</p><div className="onboarding-steps"><span className={step >= 1 ? "current" : ""}>01 <b>Tu restaurante</b></span><span className={step >= 2 ? "current" : ""}>02 <b>Tu equipo</b></span><span className={step >= 3 ? "current" : ""}>03 <b>Confirmación</b></span></div></div><div className="onboarding-form"><div className="form-progress"><span style={{ width: `${step * 33.33}%` }} /></div>{error && <p className="login-error">{error}</p>}{step === 1 && <><div className="eyebrow">PASO 1 DE 3</div><h2>Cuéntanos sobre tu restaurante</h2><p className="form-intro">Esto ayudará a personalizar tu panel y tu menú.</p><label>Nombre del restaurante<input autoFocus name="restaurant" autoComplete="organization" value={form.restaurant} onChange={update("restaurant")} placeholder="Ej. La Esquina" /></label><label>¿Qué tipo de restaurante es?<select><option>Restaurante casual</option><option>Cafetería</option><option>Comida rápida</option><option>Bar o gastrobar</option></select></label><button className="primary-button form-next" disabled={!form.restaurant} onClick={() => setStep(2)}>Continuar <span>→</span></button></>}{step === 2 && <><div className="eyebrow">PASO 2 DE 3</div><h2>Crea tu acceso de administrador</h2><p className="form-intro">Serás la persona encargada de configurar productos y revisar pedidos.</p><label>Tu nombre<input autoFocus name="name" autoComplete="name" value={form.owner} onChange={update("owner")} placeholder="Ej. Camila Rodríguez" /></label><label>Correo de trabajo<input type="email" name="email" autoComplete="email" value={form.email} onChange={update("email")} placeholder="tu@restaurante.com" /></label><label>Contraseña<span className="password-field"><input type={showPassword ? "text" : "password"} name="new-password" autoComplete="new-password" value={form.password} onChange={update("password")} placeholder="Mínimo 8 caracteres" /><button type="button" className="password-toggle" onClick={() => setShowPassword((visible) => !visible)} aria-label={showPassword ? "Ocultar contraseña" : "Mostrar contraseña"}>{showPassword ? "Ocultar" : "Ver"}</button></span></label><div className="form-row"><button className="secondary-button" onClick={() => setStep(1)}>Atrás</button><button className="primary-button form-next" disabled={!form.owner || !form.email || form.password.length < 8} onClick={() => setStep(3)}>Continuar <span>→</span></button></div></>}{step === 3 && <><div className="eyebrow">PASO 3 DE 3</div><h2>Elige cómo empezar</h2><p className="form-intro">Prueba RestoBot AI durante 14 días. No te pediremos tarjeta.</p><div className="checkout-plan"><span>✹</span><div><b>Crecimiento</b><small>Todo lo que necesitas para comenzar</small></div><strong>$69 <small>/ mes</small></strong></div><div className="demo-payment"><span>▣</span><div><b>Pasarela de pago demo</b><small>En producción conectarás Stripe o Wompi.</small></div><span className="demo-badge">DEMO</span></div><label className="check-label"><input type="checkbox" defaultChecked /> Acepto los términos y quiero iniciar mi prueba gratis.</label><div className="form-row"><button className="secondary-button" onClick={() => setStep(2)}>Atrás</button><button className="primary-button form-next" disabled={loading} onClick={createSpace}>{loading ? "Creando..." : "Crear mi espacio"} <span>{loading ? "..." : "✓"}</span></button></div></>}</div></div></div>;
}
