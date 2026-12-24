import { FormEvent, useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { openPortalAssistant } from "@/components/AssistantWidget";
import { LatoucheAvatar } from "@/components/LatoucheAvatar";
import { EmptyState, ErrorState, SkeletonCards } from "@/components/UiStates";
import {
  Announcement,
  apiFetch,
  CalendarEvent,
  Club,
  PedagogicalResource,
  TimetableOverview,
  UserProfile,
} from "@/lib/api";
import { useAuth } from "@/lib/auth";
import {
  countdownLabel,
  formatHour,
  formatShortDate,
  KIND_LABELS,
  relativeDay,
  roomLabel,
} from "@/lib/timetable";
import "@/styles/timetable.css";

const PUBLIC_SERVICES = [
  {
    to: "/emploi-du-temps",
    tag: "Aujourd'hui",
    title: "Emploi du temps",
    description:
      "Votre prochaine séance, la salle et les changements d'horaire en temps réel pour votre promotion.",
    cta: "Consulter mes cours",
    variant: "service-card-featured-navy",
  },
  {
    to: "/annonces",
    tag: "Officiel · Nouveau",
    title: "Annonces officielles",
    description:
      "Les communiqués vérifiés de la direction ESIH et de vos délégués, filtrés pour votre filière.",
    cta: "Lire les annonces",
    variant: "service-card-featured-crimson",
  },
  {
    to: "/calendrier",
    tag: "Prochains examens",
    title: "Calendrier académique",
    description:
      "Examens, dates limites et événements du campus avec vue mois et export iCal (.ics).",
    cta: "Voir les échéances",
    variant: "",
  },
  {
    to: "/ressources",
    tag: "Récentes",
    title: "Ressources pédagogiques",
    description:
      "Supports de cours, fiches et anciens sujets d'examen validés par les enseignants.",
    cta: "Explorer la bibliothèque",
    variant: "",
  },
  {
    to: "/clubs",
    tag: "Suggestions",
    title: "Clubs et vie étudiante",
    description:
      "Découvrez les clubs actifs (ARIS, Cybersécurité…) et rejoignez la communauté campus.",
    cta: "Découvrir les clubs",
    variant: "",
  },
  {
    to: "/recherche",
    tag: "Raccourci Ctrl+K",
    title: "Recherche globale",
    description:
      "Retrouvez en quelques secondes un cours, une annonce, un examen ou une ressource.",
    cta: "Lancer une recherche",
    variant: "",
  },
];

function AssistantPromptBar({ placeholder }: { placeholder: string }) {
  const [question, setQuestion] = useState("");

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    openPortalAssistant(question.trim());
    setQuestion("");
  }

  return (
    <form className="assistant-entry-bar" onSubmit={handleSubmit} role="search" aria-label="Demander à M. Latouche, l'assistant du portail">
      <span className="assistant-entry-icon" aria-hidden="true">
        <LatoucheAvatar size={32} />
      </span>
      <input
        type="text"
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        placeholder={placeholder}
        aria-label="Poser une question à l'assistant du portail"
      />
      <button type="submit" className="btn btn-navy">
        Demander
      </button>
    </form>
  );
}

function StudentDashboard({ user }: { user: UserProfile }) {
  const [timetable, setTimetable] = useState<TimetableOverview | null>(null);
  const [announcements, setAnnouncements] = useState<Announcement[]>([]);
  const [events, setEvents] = useState<CalendarEvent[]>([]);
  const [resources, setResources] = useState<PedagogicalResource[]>([]);
  const [clubs, setClubs] = useState<Club[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [tt, ann, ev, res, cl] = await Promise.all([
        apiFetch<TimetableOverview>("/timetable/overview"),
        apiFetch<Announcement[]>("/announcements"),
        apiFetch<CalendarEvent[]>("/events"),
        apiFetch<PedagogicalResource[]>("/resources"),
        apiFetch<Club[]>("/clubs"),
      ]);
      setTimetable(tt);
      setAnnouncements(ann.slice(0, 4));
      setEvents(ev.filter((e) => new Date(e.ends_at) >= new Date()).slice(0, 3));
      setResources(res.slice(0, 4));
      setClubs(cl.slice(0, 3));
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Impossible de charger votre tableau de bord pour le moment.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  const firstName = user.display_name.split(" ")[0];
  const todayLabel = new Intl.DateTimeFormat("fr-FR", {
    weekday: "long",
    day: "numeric",
    month: "long",
  }).format(new Date());

  const today = timetable?.today ?? "";
  const next = timetable?.next_session ?? null;
  const nextIsToday = next !== null && next.date === today;
  const countdown = next ? countdownLabel(next) : null;
  const currentModules = timetable?.current_modules ?? [];
  const changes = timetable?.changes ?? [];
  const classInfo = timetable?.promotion ?? null;

  return (
    <div className="dashboard-layout">
      {/* 1. Bonjour + nom + promotion */}
      <section className="dashboard-greeting" aria-labelledby="dashboard-title">
        <div>
          <p className="dashboard-date">{todayLabel}</p>
          <h1 id="dashboard-title">Bonjour, {firstName}</h1>
          <div className="dashboard-meta">
            <span className="badge badge-navy">Espace ESIH</span>
            {classInfo && (
              <span className="badge">
                {classInfo.label} · {roomLabel(classInfo.room)}
              </span>
            )}
            {user.roles.map((r) => (
              <span key={r} className="badge">
                {r}
              </span>
            ))}
          </div>
        </div>
        <div className="dashboard-greeting-actions">
          <Link to="/emploi-du-temps" className="btn btn-navy">
            Emploi du temps
          </Link>
          <Link to="/profil" className="btn btn-secondary">
            Mon profil
          </Link>
        </div>
      </section>

      {loading && <SkeletonCards count={4} />}
      {error && <ErrorState message={error} onRetry={() => void loadDashboard()} />}

      {!loading && !error && (
        <>
          {/* 2. Prochaine session ("Aujourd'hui") + 3. Changements importants */}
          <div className="dashboard-primary-grid">
            <section className="card next-session-card" aria-labelledby="titre-aujourdhui">
              <div className="section-head">
                <span className="badge badge-navy">
                  {next ? (nextIsToday ? "Aujourd'hui" : "Prochaine séance") : "Aujourd'hui"}
                </span>
                {countdown && <span className="badge badge-accent">{countdown}</span>}
              </div>

              {next ? (
                <>
                  <h2 id="titre-aujourdhui" className="next-session-title">
                    {next.course_title}
                  </h2>
                  <p className="muted" style={{ margin: "0 0 0.85rem" }}>
                    {next.course_code} · {KIND_LABELS[next.kind]} · Avec{" "}
                    <strong>{next.teacher_name}</strong>
                  </p>
                  <div className="next-session-facts">
                    <div>
                      <span className="fact-label">Quand</span>
                      <strong>
                        {relativeDay(next.date, today)}, {formatHour(next.start_time)} –{" "}
                        {formatHour(next.end_time)}
                      </strong>
                    </div>
                    <div>
                      <span className="fact-label">Salle</span>
                      <strong>{roomLabel(next.room)}</strong>
                    </div>
                  </div>
                  {(next.note || next.change_note) && (
                    <div className="alert alert-warn" style={{ marginTop: "0.9rem", marginBottom: 0 }}>
                      {next.change_note ? (
                        <>
                          <strong>Changement signalé :</strong> {next.change_note}
                        </>
                      ) : (
                        next.note
                      )}
                    </div>
                  )}
                </>
              ) : (
                <>
                  <h2 id="titre-aujourdhui" className="next-session-title">
                    Aucune séance prévue
                  </h2>
                  <p className="muted" style={{ margin: "0.35rem 0 1rem" }}>
                    {classInfo
                      ? "Le planning de votre classe n'a pas encore été publié pour les prochaines semaines."
                      : "Indiquez votre classe dans votre profil pour voir votre emploi du temps."}
                  </p>
                </>
              )}

              {currentModules.length > 0 && (
                <div className="tt-block-mini" aria-label="Bloc intensif en cours">
                  <span className="fact-label">Bloc en cours</span>
                  <ul>
                    {currentModules.map((m) => {
                      const pct = m.days_total ? Math.round((m.days_done / m.days_total) * 100) : 0;
                      return (
                        <li key={m.id}>
                          <div className="tt-block-mini-top">
                            <strong>{m.course_title}</strong>
                            <span className="muted">{m.slot_label}</span>
                          </div>
                          <div
                            className="tt-progress"
                            role="progressbar"
                            aria-valuemin={0}
                            aria-valuemax={m.total_hours}
                            aria-valuenow={m.hours_done}
                            aria-label={`${m.course_title} : ${m.hours_done} h sur ${m.total_hours} h`}
                          >
                            <span style={{ width: `${pct}%` }} />
                          </div>
                          <span className="tt-block-mini-meta">
                            {m.hours_done} h / {m.total_hours} h · Intra {formatShortDate(m.intra_date)} ·
                            Final {formatShortDate(m.final_date)}
                          </span>
                        </li>
                      );
                    })}
                  </ul>
                </div>
              )}

              <div style={{ marginTop: "1.1rem" }}>
                <Link to="/emploi-du-temps" className="btn btn-navy">
                  Voir l&apos;emploi du temps complet
                </Link>
              </div>
            </section>

            <section className="card changes-card" aria-labelledby="titre-changements">
              <div className="section-head">
                <h2 id="titre-changements" style={{ margin: 0 }}>
                  Changements d&apos;horaire
                </h2>
                {changes.length > 0 && (
                  <span className="badge badge-warn">{changes.length} alerte(s)</span>
                )}
              </div>
              {changes.length === 0 ? (
                <p className="muted" style={{ margin: "0.75rem 0 0" }}>
                  Aucun changement signalé sur les matières de votre bloc.
                </p>
              ) : (
                <ul className="dash-list">
                  {changes.map((c) => (
                    <li key={c.id} className="dash-list-item dash-list-warn">
                      <strong>
                        {c.course_title} · {c.slot_label}
                      </strong>
                      <span className="muted">{c.change_note}</span>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>

          {/* 4. Annonces récentes & 5. Prochains examens ou échéances */}
          <div className="grid">
            <section className="card" aria-labelledby="titre-annonces-dash">
              <div className="section-head">
                <h2 id="titre-annonces-dash" style={{ margin: 0 }}>
                  Annonces récentes
                </h2>
                <Link to="/annonces" className="section-link">
                  Tout voir →
                </Link>
              </div>
              {announcements.length === 0 ? (
                <p className="muted" style={{ margin: "0.75rem 0 0" }}>
                  Aucune annonce publiée pour votre promotion.
                </p>
              ) : (
                <ul className="dash-list">
                  {announcements.map((a) => (
                    <li key={a.id} className="dash-list-item">
                      <div className="dash-item-top">
                        <strong>{a.title}</strong>
                        {a.is_pinned && <span className="badge badge-accent">Épinglée</span>}
                      </div>
                      <span className="muted">
                        {a.category} · {new Date(a.published_at).toLocaleDateString("fr-FR")}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <section className="card" aria-labelledby="titre-echeances-dash">
              <div className="section-head">
                <h2 id="titre-echeances-dash" style={{ margin: 0 }}>
                  Prochains examens et échéances
                </h2>
                <Link to="/calendrier" className="section-link">
                  Calendrier →
                </Link>
              </div>
              {(timetable?.upcoming_exams.length ?? 0) === 0 && events.length === 0 ? (
                <p className="muted" style={{ margin: "0.75rem 0 0" }}>
                  Aucune évaluation ni échéance planifiée prochainement.
                </p>
              ) : (
                <ul className="dash-list">
                  {timetable?.upcoming_exams.map((ex) => (
                    <li key={`${ex.module_id}-${ex.date}-${ex.kind}`} className="dash-list-item">
                      <div className="dash-item-top">
                        <strong>
                          {ex.kind === "final" ? "Journée d'examens finaux" : `Intra · ${ex.course_title}`}
                        </strong>
                        <span className={`badge tt-kind-${ex.kind}`}>{KIND_LABELS[ex.kind]}</span>
                      </div>
                      <span className="muted">
                        {relativeDay(ex.date, today)}
                        {ex.kind === "final"
                          ? ` · ${ex.room ? roomLabel(ex.room) : "Salle communiquée par l'administration"}`
                          : ex.kind === "intra"
                            ? ` · ${formatHour(ex.start_time)} · ${roomLabel(ex.room)}`
                            : ` · ${ex.note ?? ""}`}
                      </span>
                    </li>
                  ))}
                  {events.map((ev) => (
                    <li key={ev.id} className="dash-list-item">
                      <div className="dash-item-top">
                        <strong>{ev.title}</strong>
                        <span className="badge">{ev.category}</span>
                      </div>
                      <span className="muted">
                        {new Date(ev.starts_at).toLocaleDateString("fr-FR", {
                          day: "numeric",
                          month: "short",
                          hour: "2-digit",
                          minute: "2-digit",
                        })}{" "}
                        · {ev.location}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>

          {/* 6. Ressources récentes & 7. Activités des clubs */}
          <div className="grid">
            <section className="card" aria-labelledby="titre-ressources-dash">
              <div className="section-head">
                <h2 id="titre-ressources-dash" style={{ margin: 0 }}>
                  Ressources récentes
                </h2>
                <Link to="/ressources" className="section-link">
                  Bibliothèque →
                </Link>
              </div>
              {resources.length === 0 ? (
                <EmptyState
                  title="Aucune ressource récente"
                  description="Les supports validés par vos enseignants apparaîtront ici."
                  actionLabel="Voir la bibliothèque"
                  actionTo="/ressources"
                />
              ) : (
                <ul className="dash-list">
                  {resources.map((r) => (
                    <li key={r.id} className="dash-list-item">
                      <strong>{r.title}</strong>
                      <span className="muted">
                        {r.course_name} · {r.resource_type}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <section className="card" aria-labelledby="titre-clubs-dash">
              <div className="section-head">
                <h2 id="titre-clubs-dash" style={{ margin: 0 }}>
                  Activités des clubs
                </h2>
                <Link to="/clubs" className="section-link">
                  Explorer →
                </Link>
              </div>
              {clubs.length === 0 ? (
                <p className="muted" style={{ margin: "0.75rem 0 0" }}>
                  Aucun club actif répertorié pour le moment.
                </p>
              ) : (
                <ul className="dash-list">
                  {clubs.map((c) => (
                    <li key={c.id} className="dash-list-item">
                      <div className="dash-item-top">
                        <strong>{c.name}</strong>
                        <span className="badge">{c.category}</span>
                      </div>
                      <span className="muted">{c.description.slice(0, 95)}</span>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>

          {/* 8. Assistant IA intégré au tableau de bord */}
          <section className="card dashboard-assistant-card" aria-labelledby="titre-assistant-dash">
            <div className="section-head">
              <div>
                <h2 id="titre-assistant-dash" style={{ margin: 0 }}>
                  Demander à M. Latouche
                </h2>
                <p className="muted" style={{ margin: "0.2rem 0 0", fontSize: "0.9rem" }}>
                  Retrouvez un cours, une annonce, un examen ou une ressource en langage naturel.
                </p>
              </div>
              <span className="badge badge-navy">Ctrl + J</span>
            </div>

            <AssistantPromptBar placeholder="Ex. Quel est mon prochain cours ? Quand a lieu le prochain examen ?" />

            <div className="assistant-chips" style={{ marginTop: "0.75rem" }}>
              {[
                "Mon emploi du temps",
                "Mes annonces",
                "Mes prochains examens",
                "Mes notifications",
              ].map((q) => (
                <button
                  key={q}
                  type="button"
                  className="assistant-chip"
                  onClick={() => openPortalAssistant(q)}
                >
                  {q}
                </button>
              ))}
            </div>
          </section>
        </>
      )}
    </div>
  );
}

export function HomePage() {
  const { user, loading } = useAuth();

  if (loading) {
    return <SkeletonCards count={3} />;
  }

  if (user) {
    return <StudentDashboard user={user} />;
  }

  return (
    <div className="public-home">
      <section className="esih-hero-editorial" aria-labelledby="hero-title">
        <div className="esih-hero-media">
          <img
            src="/images/hero-provisoire-ia.jpg"
            alt="Illustration provisoire : étudiants travaillant ensemble"
            className="esih-hero-img"
            loading="eager"
          />
          <div className="esih-hero-overlay" aria-hidden="true" />
        </div>

        <div className="esih-hero-content">
          <span className="hero-eyebrow">École Supérieure d&apos;Infotronique d&apos;Haïti</span>
          <h1 id="hero-title">Votre vie académique, au même endroit.</h1>
          <p className="hero-lead">
            Consultez vos cours, annonces, examens et ressources directement depuis votre espace
            ESIH.
          </p>
          <div className="esih-hero-actions">
            <Link to="/connexion" className="btn">
              Se connecter avec son compte ESIH
            </Link>
            <Link to="/inscription" className="btn btn-light">
              Créer un compte étudiant
            </Link>
          </div>
        </div>
      </section>

      <section className="home-assistant-strip" aria-label="Accès rapide à l'assistant du portail">
        <AssistantPromptBar placeholder="Demander à M. Latouche (ex. Quels sont les clubs actifs à l'ESIH ?)" />
      </section>

      <section aria-labelledby="services-heading">
        <div className="section-intro">
          <h2 id="services-heading">Services du portail ESIH</h2>
          <p className="muted" style={{ margin: "0.25rem 0 0" }}>
            Un écosystème unifié, pensé pour rester rapide et lisible sur mobile comme sur bureau.
          </p>
        </div>

        <div className="services-bento">
          {PUBLIC_SERVICES.map((item) => (
            <Link key={item.to} to={item.to} className={`service-card-link ${item.variant}`}>
              <article className="card service-card">
                <div className="service-card-top">
                  <span className="badge badge-navy">{item.tag}</span>
                </div>
                <h3>{item.title}</h3>
                <p className="muted" style={{ margin: "0.35rem 0 0.85rem", fontSize: "0.92rem" }}>
                  {item.description}
                </p>
                <span className="service-cta">{item.cta} →</span>
              </article>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
