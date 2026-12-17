import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { API_BASE_URL, apiFetch, CalendarEvent } from "@/lib/api";

const CATEGORY_LABELS: Record<string, string> = {
  exam: "Examen",
  deadline: "Échéance",
  school_event: "École",
  club_event: "Club",
};

function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString("fr-FR", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function CalendarPage() {
  const [viewMode, setViewMode] = useState<"list" | "month">("list");
  const [events, setEvents] = useState<CalendarEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const now = new Date();
  const [monthOffset, setMonthOffset] = useState(0);
  const currentMonthDate = useMemo(
    () => new Date(now.getFullYear(), now.getMonth() + monthOffset, 1),
    [monthOffset],
  );

  useEffect(() => {
    setLoading(true);
    setError(null);
    apiFetch<CalendarEvent[]>("/events")
      .then(setEvents)
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Impossible de charger le calendrier.");
      })
      .finally(() => setLoading(false));
  }, []);

  const daysInMonth = useMemo(() => {
    const year = currentMonthDate.getFullYear();
    const month = currentMonthDate.getMonth();
    const count = new Date(year, month + 1, 0).getDate();
    return Array.from({ length: count }, (_, idx) => idx + 1);
  }, [currentMonthDate]);

  const eventsByDay = useMemo(() => {
    const map = new Map<number, CalendarEvent[]>();
    const year = currentMonthDate.getFullYear();
    const month = currentMonthDate.getMonth();
    for (const ev of events) {
      const d = new Date(ev.starts_at);
      if (d.getFullYear() === year && d.getMonth() === month) {
        const day = d.getDate();
        map.set(day, [...(map.get(day) ?? []), ev]);
      }
    }
    return map;
  }, [events, currentMonthDate]);

  return (
    <section aria-labelledby="titre-calendrier">
      <div className="page-header">
        <div>
          <h1 id="titre-calendrier">Calendrier et événements</h1>
          <p className="muted" style={{ margin: "0.25rem 0 0" }}>
            Examens, échéances et événements de l&apos;ESIH et des clubs.
          </p>
        </div>
        <a href={`${API_BASE_URL}/events/ical`} className="btn btn-secondary">
          Exporter iCal (.ics)
        </a>
      </div>

      <div className="tabs" role="tablist" aria-label="Mode d'affichage">
        <button
          type="button"
          role="tab"
          aria-selected={viewMode === "list"}
          className={`tab-btn${viewMode === "list" ? " active" : ""}`}
          onClick={() => setViewMode("list")}
        >
          Vue liste
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={viewMode === "month"}
          className={`tab-btn${viewMode === "month" ? " active" : ""}`}
          onClick={() => setViewMode("month")}
        >
          Vue mois
        </button>
      </div>

      {loading && <p className="muted">Chargement des événements…</p>}

      {error && (
        <div role="alert" className="alert alert-error">
          {error}{" "}
          <Link to="/connexion" style={{ marginLeft: "0.5rem" }}>
            Se connecter
          </Link>
        </div>
      )}

      {!loading && !error && viewMode === "list" && (
        <div className="stack">
          {events.length === 0 ? (
            <div className="card">
              <p className="muted" style={{ margin: 0 }}>
                Aucun événement à venir.
              </p>
            </div>
          ) : (
            events.map((ev) => (
              <article key={ev.id} className="card">
                <div style={{ marginBottom: "0.4rem" }}>
                  <span className="badge badge-accent">
                    {CATEGORY_LABELS[ev.category] ?? ev.category}
                  </span>
                  <span className="badge">{ev.organizer_name}</span>
                </div>
                <h2>{ev.title}</h2>
                {ev.description && <p style={{ margin: "0.35rem 0" }}>{ev.description}</p>}
                <p className="muted" style={{ fontSize: "0.9rem", margin: 0 }}>
                  {formatDateTime(ev.starts_at)} → {formatDateTime(ev.ends_at)}
                  {ev.location ? ` · Lieu : ${ev.location}` : ""}
                </p>
              </article>
            ))
          )}
        </div>
      )}

      {!loading && !error && viewMode === "month" && (
        <div>
          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              marginBottom: "0.75rem",
            }}
          >
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setMonthOffset((m) => m - 1)}
            >
              ← Mois précédent
            </button>
            <strong style={{ textTransform: "capitalize" }}>
              {currentMonthDate.toLocaleDateString("fr-FR", { month: "long", year: "numeric" })}
            </strong>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setMonthOffset((m) => m + 1)}
            >
              Mois suivant →
            </button>
          </div>
          <div className="calendar-grid">
            {daysInMonth.map((day) => {
              const dayEvents = eventsByDay.get(day) ?? [];
              return (
                <div key={day} className="calendar-cell">
                  <div className="calendar-day-num">{day}</div>
                  {dayEvents.map((ev) => (
                    <div key={ev.id} style={{ marginBottom: "0.2rem", lineHeight: 1.25 }}>
                      • {ev.title}
                    </div>
                  ))}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
}

