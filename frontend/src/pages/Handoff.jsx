import { t } from "../preferences.js";
import { useEffect, useState } from "react";
import { getHandoffQueue, resolveHandoff } from "../api.js";

export default function HandoffPage() {
  const [queue, setQueue] = useState([]);
  const [error, setError] = useState(null);

  const load = () => {
    getHandoffQueue().then(setQueue).catch((err) => setError(err.message));
  };

  useEffect(() => {
    load();
  }, []);

  const handleResolve = async (phone) => {
    await resolveHandoff(phone);
    load();
  };

  if (error) return <p className="error">Error: {error} ({t("¿el backend está corriendo?")})</p>;

  return (
    <section>
      <div className="section-heading">
        <h2>{t("Atención humana")}</h2>
        <p>{t("Conversaciones que el bot no pudo resolver solo.")}</p>
      </div>
      {queue.length === 0 && <p>{t("Nadie está esperando ayuda en este momento. ✅")}</p>}
      <div className="handoff-list">
        {queue.map((c) => (
          <div key={c.phone} className="handoff-card">
            <div>
              <strong>{c.phone}</strong>
              <p>{c.reason}</p>
            </div>
            <button onClick={() => handleResolve(c.phone)}>{t("Marcar como resuelto")}</button>
          </div>
        ))}
      </div>
    </section>
  );
}
