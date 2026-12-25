import { FormEvent, KeyboardEvent as ReactKeyboardEvent, useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { LatoucheAvatar } from "@/components/LatoucheAvatar";
import { apiFetch, AssistantResponse, TimetableOverview, TimetableSession } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { formatHour, KIND_LABELS, relativeDay, roomLabel } from "@/lib/timetable";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  bullets?: string[];
  sources?: { label: string; to: string }[];
  suggestions?: string[];
}

const DEFAULT_SUGGESTIONS = [
  "Mon emploi du temps",
  "Mes annonces",
  "Mes prochains examens",
  "Mes notifications",
];

export function openPortalAssistant(question?: string) {
  window.dispatchEvent(
    new CustomEvent("esih-assistant-open", {
      detail: { question: question ?? "" },
    }),
  );
}

function firstName(displayName: string | undefined): string {
  return displayName?.trim().split(/\s+/)[0] ?? "";
}

/** Une ligne de rappel dans l'accueil : prochaine séance ou prochaine épreuve. */
function WelcomeSession({ label, session, today }: { label: string; session: TimetableSession; today: string }) {
  const isExam = session.kind !== "cours";
  return (
    <li className={`assistant-glance-item${isExam ? " is-exam" : ""}`}>
      <span className="assistant-glance-label">{label}</span>
      <strong>{session.course_title}</strong>
      <span className="assistant-glance-meta">
        {isExam && `${KIND_LABELS[session.kind]} · `}
        {relativeDay(session.date, today)}
        {session.kind !== "intra_devoir" && `, ${formatHour(session.start_time)}`}
        {session.room && ` · ${roomLabel(session.room)}`}
      </span>
    </li>
  );
}

export function AssistantWidget() {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const [compact, setCompact] = useState(false);
  const [overview, setOverview] = useState<TimetableOverview | null>(null);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);

  const inputRef = useRef<HTMLInputElement | null>(null);
  const listRef = useRef<HTMLDivElement | null>(null);
  const panelRef = useRef<HTMLElement | null>(null);
  const triggerRef = useRef<HTMLButtonElement | null>(null);
  const loadingRef = useRef(false);

  const close = useCallback(() => {
    setOpen(false);
    setTimeout(() => triggerRef.current?.focus(), 30);
  }, []);

  const sendQuestion = useCallback(async (rawText: string) => {
    const text = rawText.trim();
    if (text.length < 2 || loadingRef.current) return;
    loadingRef.current = true;

    setMessages((prev) => [...prev, { id: `u-${Date.now()}`, role: "user", text }]);
    setInput("");
    setLoading(true);

    try {
      const res = await apiFetch<AssistantResponse>("/assistant/ask", {
        method: "POST",
        body: JSON.stringify({ question: text }),
      });
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: "assistant",
          text: res.answer,
          bullets: res.bullets,
          sources: res.sources,
          suggestions: res.suggestions,
        },
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          id: `e-${Date.now()}`,
          role: "assistant",
          text: "Je ne parviens pas à joindre le serveur pour le moment. Vous pouvez accéder directement aux sections du portail.",
          sources: [
            { label: "Emploi du temps", to: "/emploi-du-temps" },
            { label: "Annonces", to: "/annonces" },
            { label: "Calendrier", to: "/calendrier" },
          ],
          suggestions: DEFAULT_SUGGESTIONS,
        },
      ]);
    } finally {
      loadingRef.current = false;
      setLoading(false);
      setTimeout(() => inputRef.current?.focus(), 20);
    }
  }, []);

  // Sur ordinateur : le bouton se replie en rond quand on descend dans la page, se déplie quand on remonte
  useEffect(() => {
    let lastY = window.scrollY;
    let ticking = false;
    function onScroll() {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(() => {
        const y = window.scrollY;
        if (y < 120) setCompact(false);
        else if (Math.abs(y - lastY) > 8) setCompact(y > lastY);
        lastY = y;
        ticking = false;
      });
    }
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "j") {
        e.preventDefault();
        setOpen((prev) => !prev);
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  useEffect(() => {
    function onOpenEvent(e: Event) {
      const custom = e as CustomEvent<{ question?: string }>;
      setOpen(true);
      const q = custom.detail?.question?.trim();
      if (q) void sendQuestion(q);
    }
    window.addEventListener("esih-assistant-open", onOpenEvent);
    return () => window.removeEventListener("esih-assistant-open", onOpenEvent);
  }, [sendQuestion]);

  useEffect(() => {
    if (!open) return;
    const t = setTimeout(() => inputRef.current?.focus(), 60);
    const mobile = window.matchMedia("(max-width: 639px)").matches;
    if (mobile) document.body.style.overflow = "hidden";
    return () => {
      clearTimeout(t);
      document.body.style.overflow = "";
    };
  }, [open]);

  // Résumé personnel affiché dans l'accueil (étudiant connecté uniquement)
  useEffect(() => {
    if (!open || !user) {
      if (!user) setOverview(null);
      return;
    }
    let cancelled = false;
    apiFetch<TimetableOverview>("/timetable/overview")
      .then((data) => {
        if (!cancelled) setOverview(data);
      })
      .catch(() => {
        if (!cancelled) setOverview(null);
      });
    return () => {
      cancelled = true;
    };
  }, [open, user]);

  useEffect(() => {
    if (listRef.current) listRef.current.scrollTop = listRef.current.scrollHeight;
  }, [messages, loading]);

  function handlePanelKeyDown(e: ReactKeyboardEvent<HTMLElement>) {
    if (e.key === "Escape") {
      e.stopPropagation();
      close();
      return;
    }
    if (e.key !== "Tab" || !panelRef.current) return;
    const focusables = panelRef.current.querySelectorAll<HTMLElement>(
      'a[href], button:not([disabled]), input:not([disabled]), [tabindex]:not([tabindex="-1"])',
    );
    if (focusables.length === 0) return;
    const first = focusables[0];
    const last = focusables[focusables.length - 1];
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault();
      first.focus();
    }
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    void sendQuestion(input);
  }

  // Prochaine épreuve distincte de la prochaine séance (sinon la même carte apparaît deux fois)
  const sameSession = (a: TimetableSession, b: TimetableSession) =>
    a.module_id === b.module_id && a.date === b.date && a.kind === b.kind;
  const nextSession = overview?.next_session ?? null;
  const nextExam =
    overview?.upcoming_exams.find((ex) => !nextSession || !sameSession(ex, nextSession)) ?? null;

  const lastAssistantId = [...messages].reverse().find((m) => m.role === "assistant")?.id;

  return (
    <>
      <button
        ref={triggerRef}
        type="button"
        className={`assistant-fab${open ? " is-hidden" : ""}${compact ? " is-compact" : ""}`}
        onClick={() => setOpen(true)}
        aria-label="Demander à M. Latouche, l'assistant du portail (Ctrl+J)"
        aria-haspopup="dialog"
        tabIndex={open ? -1 : 0}
      >
        <span className="assistant-spark" aria-hidden="true">
          <LatoucheAvatar size={30} />
        </span>
        <span className="assistant-fab-label">Demander à M. Latouche</span>
        <kbd className="assistant-kbd" aria-hidden="true">
          Ctrl J
        </kbd>
      </button>

      {open && (
        <div
          className="assistant-backdrop"
          role="presentation"
          onClick={(e) => {
            if (e.target === e.currentTarget) close();
          }}
        >
          <section
            ref={panelRef}
            className="assistant-panel"
            role="dialog"
            aria-modal="true"
            aria-labelledby="assistant-title"
            onKeyDown={handlePanelKeyDown}
          >
            <div className="assistant-grab" aria-hidden="true" />
            <header className="assistant-header">
              <div className="assistant-header-brand">
                <span className="assistant-spark assistant-spark-lg" aria-hidden="true">
                  <LatoucheAvatar size={40} />
                </span>
                <div>
                  <h2 id="assistant-title">M. Latouche</h2>
                  <p className="assistant-subtitle">Assistant du Portail Étudiant ESIH</p>
                </div>
              </div>
              <button type="button" className="icon-btn" onClick={close} aria-label="Fermer M. Latouche">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden="true">
                  <path d="M6 6l12 12M18 6L6 18" strokeLinecap="round" />
                </svg>
              </button>
            </header>

            <div className="assistant-messages" ref={listRef} aria-live="polite">
              {messages.length === 0 && (
                <div className="assistant-welcome">
                  <div className="assistant-welcome-hero">
                    <LatoucheAvatar size={72} />
                    <div>
                      <p className="assistant-welcome-title">
                        {user ? `Bonjour ${firstName(user.display_name)},` : "Bonjour,"}
                        <br />
                        je suis M. Latouche.
                      </p>
                      <p className="assistant-welcome-text">
                        {user
                          ? "Posez-moi vos questions sur vos cours, vos examens et la vie à l'ESIH."
                          : "Je réponds aux questions sur le portail. Connectez-vous pour vos cours et examens."}
                      </p>
                    </div>
                  </div>

                  {user && overview && (nextSession || nextExam) && (
                    <ul className="assistant-glance" aria-label="En un coup d'œil">
                      {nextSession && (
                        <WelcomeSession
                          label={nextSession.kind === "cours" ? "Prochain cours" : "Prochaine épreuve"}
                          session={nextSession}
                          today={overview.today}
                        />
                      )}
                      {nextExam && (
                        <WelcomeSession
                          label={nextSession && nextSession.kind !== "cours" ? "Épreuve suivante" : "Prochaine épreuve"}
                          session={nextExam}
                          today={overview.today}
                        />
                      )}
                    </ul>
                  )}

                  {!user && (
                    <Link to="/connexion" className="assistant-login-link" onClick={() => setOpen(false)}>
                      Se connecter pour des réponses personnalisées →
                    </Link>
                  )}

                  <p className="assistant-chips-label">Suggestions</p>
                  <div className="assistant-chips">
                    {DEFAULT_SUGGESTIONS.map((chip) => (
                      <button key={chip} type="button" className="assistant-chip" onClick={() => void sendQuestion(chip)}>
                        {chip}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {messages.map((msg) =>
                msg.role === "user" ? (
                  <div key={msg.id} className="assistant-bubble assistant-bubble-user">
                    {msg.text}
                  </div>
                ) : (
                  <article key={msg.id} className="assistant-bubble assistant-bubble-bot">
                    <p className="assistant-answer">{msg.text}</p>

                    {msg.bullets && msg.bullets.length > 0 && (
                      <ul className="assistant-bullets">
                        {msg.bullets.map((b, i) => (
                          <li key={i}>{b}</li>
                        ))}
                      </ul>
                    )}

                    {msg.sources && msg.sources.length > 0 && (
                      <div className="assistant-sources" aria-label="Sources">
                        {msg.sources.map((src) => (
                          <Link
                            key={`${src.to}-${src.label}`}
                            to={src.to}
                            className="assistant-source-link"
                            onClick={() => setOpen(false)}
                          >
                            {src.label}
                            <span aria-hidden="true">→</span>
                          </Link>
                        ))}
                      </div>
                    )}

                    {msg.id === lastAssistantId && !loading && msg.suggestions && msg.suggestions.length > 0 && (
                      <div className="assistant-chips assistant-followups" aria-label="Suggestions">
                        {msg.suggestions.map((chip) => (
                          <button
                            key={chip}
                            type="button"
                            className="assistant-chip"
                            onClick={() => void sendQuestion(chip)}
                          >
                            {chip}
                          </button>
                        ))}
                      </div>
                    )}
                  </article>
                ),
              )}

              {loading && (
                <div className="assistant-typing" role="status">
                  <span className="sr-only">Consultation de vos sources ESIH…</span>
                  <span className="assistant-dot" />
                  <span className="assistant-dot" />
                  <span className="assistant-dot" />
                </div>
              )}
            </div>

            <form className="assistant-form" onSubmit={handleSubmit}>
              <input
                ref={inputRef}
                type="text"
                minLength={2}
                maxLength={400}
                placeholder="Posez votre question à M. Latouche…"
                aria-label="Poser une question à M. Latouche"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                enterKeyHint="send"
              />
              <button
                type="submit"
                className="assistant-send"
                disabled={loading || input.trim().length < 2}
                aria-label="Envoyer la question"
              >
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden="true">
                  <path d="M5 12h14M13 6l6 6-6 6" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </button>
            </form>
            <p className="assistant-disclaimer" role="note">
              Peut faire des erreurs · Accède uniquement à vos données autorisées · Vérifiez via les sources officielles.
            </p>
          </section>
        </div>
      )}
    </>
  );
}
