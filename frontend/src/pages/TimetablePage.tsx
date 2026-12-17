import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiFetch, TimetableEntry } from "@/lib/api";

const DAYS: { id: number; label: string }[] = [
  { id: 0, label: "Toute la semaine" },
  { id: 1, label: "Lundi" },
  { id: 2, label: "Mardi" },
  { id: 3, label: "Mercredi" },
  { id: 4, label: "Jeudi" },
  { id: 5, label: "Vendredi" },
  { id: 6, label: "Samedi" },
];

const DAY_NAMES: Record<number, string> = {
  1: "Lundi",
  2: "Mardi",
  3: "Mercredi",
  4: "Jeudi",
  5: "Vendredi",
  6: "Samedi",
  7: "Dimanche",
};

function formatTime(raw: string): string {
  return raw.slice(0, 5);
}

export function TimetablePage() {
  const [selectedDay, setSelectedDay] = useState<number>(0);
  const [entries, setEntries] = useState<TimetableEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    const query = selectedDay > 0 ? `?day_of_week=${selectedDay}` : "";
    apiFetch<TimetableEntry[]>(`/timetable${query}`)
      .then(setEntries)
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Impossible de charger l'emploi du temps.");
      })
      .finally(() => setLoading(false));
  }, [selectedDay]);

  return (
    <section aria-labelledby="titre-edt">
      <div className="page-header">
        <div>
          <h1 id="titre-edt">Emploi du temps</h1>
          <p className="muted" style={{ margin: "0.25rem 0 0" }}>
            Séances de votre promotion avec signalement des changements de salle ou d&apos;horaire.
          </p>
        </div>
      </div>

      <div className="tabs" role="tablist" aria-label="Filtrer par jour">
        {DAYS.map((day) => (
          <button
            key={day.id}
            type="button"
            role="tab"
            aria-selected={selectedDay === day.id}
            className={`tab-btn${selectedDay === day.id ? " active" : ""}`}
            onClick={() => setSelectedDay(day.id)}
          >
            {day.label}
          </button>
        ))}
      </div>

      {loading && <p className="muted">Chargement des cours…</p>}

      {error && (
        <div role="alert" className="alert alert-error">
          {error}{" "}
          <Link to="/connexion" style={{ marginLeft: "0.5rem" }}>
            Se connecter
          </Link>
        </div>
      )}

      {!loading && !error && entries.length === 0 && (
        <div className="card">
          <p className="muted" style={{ margin: 0 }}>
            Aucun cours trouvé pour cette sélection. Vérifiez que votre promotion est bien définie
            dans votre <Link to="/profil">profil</Link>.
          </p>
        </div>
      )}

      <div className="stack">
        {entries.map((entry) => (
          <article key={entry.id} className="card">
            <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
              <div>
                <span className="badge badge-accent">{entry.course_code}</span>
                <span className="badge">
                  {DAY_NAMES[entry.day_of_week] ?? `Jour ${entry.day_of_week}`} ·{" "}
                  {formatTime(entry.start_time)} – {formatTime(entry.end_time)}
                </span>
              </div>
              <strong>Salle : {entry.room}</strong>
            </div>
            <h2 style={{ marginTop: "0.6rem" }}>{entry.course_title}</h2>
            <p className="muted" style={{ margin: 0 }}>
              Enseignant : {entry.teacher_name}
            </p>
            {entry.change_note && (
              <div className="alert alert-warn" style={{ marginTop: "0.75rem", marginBottom: 0 }}>
                Changement signalé : {entry.change_note}
              </div>
            )}
          </article>
        ))}
      </div>
    </section>
  );
}

