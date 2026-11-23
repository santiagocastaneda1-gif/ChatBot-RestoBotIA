export default function ExperienceChooserPage() {
  const go = (path) => {
    window.location.assign(path);
  };

  return (
    <main className="experience-chooser">
      <section className="chooser-copy">
        <span className="brand-symbol">✦</span>
        <div className="eyebrow">BIENVENIDO A RESTOBOT AI</div>
        <h1>¿Cómo quieres<br /><span>usar la plataforma?</span></h1>
        <p>Descubre restaurantes locales o administra el tuyo desde un solo espacio.</p>
      </section>
      <section className="chooser-options" aria-label="Elegir experiencia">
        <button className="experience-card customer" onClick={() => go("/explorar")}>
          <span className="experience-icon">⌕</span>
          <div>
            <small>EXPERiencia pública</small>
            <h2>Soy cliente</h2>
            <p>Explora restaurantes, consulta menús y realiza pedidos.</p>
          </div>
          <span className="experience-arrow">→</span>
        </button>
        <button className="experience-card restaurant" onClick={() => go("/login")}>
          <span className="experience-icon">▦</span>
          <div>
            <small>ESPACIO OPERATIVO</small>
            <h2>Soy restaurante</h2>
            <p>Ingresa al panel administrativo de tu negocio.</p>
          </div>
          <span className="experience-arrow">→</span>
        </button>
      </section>
    </main>
  );
}
