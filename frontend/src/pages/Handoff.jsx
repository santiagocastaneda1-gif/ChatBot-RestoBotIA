import { useCallback, useEffect, useRef, useState } from "react";
import { t } from "../preferences.js";
import {
  claimConversation,
  closeConversation,
  getConversationMessages,
  getHandoffQueue,
  sendStaffMessage,
} from "../api.js";

export default function HandoffPage() {
  const [queue, setQueue] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [messages, setMessages] = useState([]);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);
  const messagesPaneRef = useRef(null);
  const shouldStickToBottomRef = useRef(true);

  const loadQueue = useCallback(async () => {
    try {
      const items = await getHandoffQueue();
      setQueue(items);
      setSelectedId((current) => current && items.some((item) => item.session_id === current)
        ? current : (items[0]?.session_id || ""));
    } catch (err) {
      setError(err.message);
    }
  }, []);

  const loadMessages = useCallback(async (sessionId) => {
    if (!sessionId) return;
    try {
      const pane = messagesPaneRef.current;
      const isNearBottom = !pane || pane.scrollHeight - pane.scrollTop - pane.clientHeight < 120;
      const data = await getConversationMessages(sessionId);
      shouldStickToBottomRef.current = isNearBottom;
      setMessages(data.messages || []);
    } catch (err) {
      setError(err.message);
    }
  }, []);

  useEffect(() => {
    loadQueue();
    const timer = window.setInterval(loadQueue, 3500);
    return () => window.clearInterval(timer);
  }, [loadQueue]);

  useEffect(() => {
    if (!selectedId) {
      setMessages([]);
      return undefined;
    }
    shouldStickToBottomRef.current = true;
    loadMessages(selectedId);
    const timer = window.setInterval(() => loadMessages(selectedId), 1600);
    return () => window.clearInterval(timer);
  }, [selectedId, loadMessages]);

  useEffect(() => {
    if (!shouldStickToBottomRef.current) return;
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
    shouldStickToBottomRef.current = false;
  }, [messages]);

  const selected = queue.find((item) => item.session_id === selectedId);

  const handleClaim = async () => {
    if (!selectedId) return;
    setError("");
    try {
      await claimConversation(selectedId);
      await loadQueue();
      await loadMessages(selectedId);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleSend = async (event) => {
    event.preventDefault();
    const content = draft.trim();
    if (!content || !selectedId || loading) return;
    setLoading(true);
    setError("");
    try {
      await sendStaffMessage(selectedId, content);
      setDraft("");
      await loadMessages(selectedId);
      await loadQueue();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleClose = async () => {
    if (!selectedId) return;
    setError("");
    try {
      await closeConversation(selectedId);
      setSelectedId("");
      setMessages([]);
      await loadQueue();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <section className="handoff-workspace">
      <div className="section-heading">
        <h2>{t("Atención humana")}</h2>
        <p>{t("Atiende en tiempo real las conversaciones que los clientes transfieren al restaurante.")}</p>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="handoff-inbox">
        <aside className="handoff-inbox-list">
          <div className="handoff-inbox-title">
            <strong>{t("Conversaciones pendientes")}</strong>
            <span>{queue.length}</span>
          </div>
          {queue.length === 0 ? (
            <p className="handoff-empty">{t("No hay clientes esperando atención.")}</p>
          ) : queue.map((item) => (
            <button
              type="button"
              key={item.session_id}
              className={`handoff-conversation-item${selectedId === item.session_id ? " active" : ""}`}
              onClick={() => { setError(""); setSelectedId(item.session_id); }}
            >
              <span className="handoff-conversation-top"><strong>{item.customer}</strong><small>{item.message_count} {t("mensajes")}</small></span>
              <span className="handoff-conversation-preview">{item.last_message}</span>
              <span className="handoff-conversation-meta">{item.assigned_staff ? `${t("Atiende")}: ${item.assigned_staff}` : t("Sin asignar")}</span>
            </button>
          ))}
        </aside>

        <div className="handoff-thread">
          {!selected ? (
            <div className="handoff-thread-empty">
              <span>✦</span>
              <h3>{t("Selecciona una conversación")}</h3>
              <p>{t("Los mensajes nuevos de tus clientes aparecerán aquí automáticamente.")}</p>
            </div>
          ) : (
            <>
              <header className="handoff-thread-header">
                <div className="handoff-contact">
                  <span className="handoff-contact-avatar" aria-hidden="true">{(selected.customer || "C").trim().charAt(0).toUpperCase()}</span>
                  <div>
                  <strong>{t("Cliente web")}</strong>
                  <small>{selected.assigned_staff ? `${t("Atiende")}: ${selected.assigned_staff}` : t("Esperando que un empleado tome el chat")}</small>
                  </div>
                </div>
                <div className="handoff-thread-actions">
                  {!selected.assigned_staff && <button type="button" onClick={handleClaim}>{t("Tomar conversación")}</button>}
                  <button type="button" className="handoff-close-button" onClick={handleClose}>{t("Finalizar atención")}</button>
                </div>
              </header>
              <div className="handoff-thread-messages" ref={messagesPaneRef} aria-live="polite">
                {messages.map((item) => (
                  <article key={item.id} className={`handoff-message ${item.role}`}>
                    <small>{item.role === "user" ? t("Cliente") : item.role === "staff" ? (item.sender_name || t("Personal del restaurante")) : item.role === "system" ? t("Sistema") : t("Asistente")}</small>
                    <p>{item.content}</p>
                    {item.created_at && <time>{new Date(item.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</time>}
                  </article>
                ))}
                <div ref={bottomRef} />
              </div>
              <form className="handoff-reply-form" onSubmit={handleSend}>
                <input value={draft} onChange={(event) => setDraft(event.target.value)}
                  placeholder={t("Escribe tu respuesta al cliente...")} maxLength={2000} aria-label={t("Mensaje para el cliente")} />
                <button type="submit" disabled={!draft.trim() || loading} aria-label={t("Enviar mensaje")}>{loading ? t("Enviando...") : <><span>{t("Enviar")}</span><span aria-hidden="true">↗</span></>}</button>
              </form>
            </>
          )}
        </div>
      </div>
    </section>
  );
}
