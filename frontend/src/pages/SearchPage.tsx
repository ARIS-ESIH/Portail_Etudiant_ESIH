import { FormEvent, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { EmptyState, ErrorState, SkeletonCards } from "@/components/UiStates";
import { apiFetch, GlobalSearchResult } from "@/lib/api";
import { formatShortDate, roomLabel } from "@/lib/timetable";

const RECENT_KEY = "esih-recent-searches";
const FREQUENT_SEARCHES = ["examen", "algorithmique", "ARIS", "salle", "inscription"];
const USEFUL_PAGES = [
  { label: "Emploi du temps", to: "/emploi-du-temps", hint: "Séances et salles par promotion" },
  { label: "Annonces officielles", to: "/annonces", hint: "Communiqués ESIH et délégués" },
  { label: "Calendrier académique", to: "/calendrier", hint: "Examens et export iCal" },
  { label: "Ressources pédagogiques", to: "/ressources", hint: "Supports validés et anciens sujets" },
  { label: "Clubs et activités", to: "/clubs", hint: "Vie associative sur le campus" },
  { label: "Notifications", to: "/notifications", hint: "Alertes prioritaires" },
];

export function SearchPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [query, setQuery] = useState(searchParams.get("q") ?? "");
  const [results, setResults] = useState<GlobalSearchResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [recent, setRecent] = useState<string[]>(() => {
    try {
      const raw = localStorage.getItem(RECENT_KEY);
      return raw ? (JSON.parse(raw) as string[]) : [];
    } catch {
      return [];
    }
  });

  function saveRecent(term: string) {
    const clean = term.trim();
    if (clean.length < 2) return;
    setRecent((prev) => {
      const next = [clean, ...prev.filter((item) => item.toLowerCase() !== clean.toLowerCase())].slice(0, 6);
      localStorage.setItem(RECENT_KEY, JSON.stringify(next));
      return next;
    });
  }

  async function runSearch(term: string) {
    const clean = term.trim();
    if (clean.length < 2) {
      setResults(null);
      setError(null);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<GlobalSearchResult>(
        `/search?q=${encodeURIComponent(clean)}`,
      );
      setResults(data);
      saveRecent(clean);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur lors de la recherche.");
    } finally {
      setLoading(false);
    }
  }

  // Recherche automatique dès 2 caractères (avec debounce léger pour limiter le trafic mobile)
  useEffect(() => {
    const clean = query.trim();
    if (clean.length < 2) {
      setResults(null);
      return;
    }
    const timer = window.setTimeout(() => {
      void runSearch(clean);
    }, 300);
    return () => window.clearTimeout(timer);
  }, [query]);

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (query.trim().length < 2) return;
    setSearchParams({ q: query.trim() });
    void runSearch(query.trim());
  }

  const matchedPages =
    query.trim().length >= 2
      ? USEFUL_PAGES.filter(
          (p) =>
            p.label.toLowerCase().includes(query.trim().toLowerCase()) ||
            p.hint.toLowerCase().includes(query.trim().toLowerCase()),
        )
      : USEFUL_PAGES;

  const totalCount = results
    ? results.announcements.length +
      (results.courses?.length ?? 0) +
      results.events.length +
      results.resources.length +
      results.clubs.length +
      matchedPages.length
    : 0;

  return (
    <section aria-labelledby="titre-recherche">
      <div className="page-header">
        <div>
          <h1 id="titre-recherche">Recherche globale</h1>
          <p className="muted" style={{ margin: "0.25rem 0 0" }}>
            Annonces, cours, examens, ressources, clubs et pages utiles dès 2 caractères.
          </p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="search-bar-form">
        <input
          type="text"
          minLength={2}
          required
          aria-label="Terme de recherche"
          placeholder="Ex. examen, algorithmique, salle A1, ARIS…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <button type="submit" className="btn btn-navy" disabled={loading}>
          {loading ? "Recherche…" : "Rechercher"}
        </button>
      </form>

      <div className="search-suggestions-row">
        {recent.length > 0 && (
          <div className="search-chip-group">
            <span className="muted" style={{ fontSize: "0.82rem", fontWeight: 600 }}>
              Récents :
            </span>
            {recent.map((term) => (
              <button
                key={term}
                type="button"
                className="assistant-chip"
                onClick={() => setQuery(term)}
              >
                {term}
              </button>
            ))}
          </div>
        )}

        <div className="search-chip-group">
          <span className="muted" style={{ fontSize: "0.82rem", fontWeight: 600 }}>
            Recherches fréquentes :
          </span>
          {FREQUENT_SEARCHES.map((term) => (
            <button
              key={term}
              type="button"
              className="assistant-chip"
              onClick={() => setQuery(term)}
            >
              {term}
            </button>
          ))}
        </div>
      </div>

      {loading && <SkeletonCards count={4} />}

      {error && (
        <ErrorState
          message={error}
          onRetry={() => void runSearch(query)}
          showLoginLink={error.toLowerCase().includes("authentification")}
        />
      )}

      {!loading && !error && results && totalCount === 0 && (
        <EmptyState
          title={`Aucun résultat pour « ${query} »`}
          description="Essayez un autre mot-clé (nom d'un cours, d'une salle, d'un club ou d'un examen)."
          actionLabel="Effacer la recherche"
          onAction={() => setQuery("")}
        />
      )}

      {!loading && !error && results && totalCount > 0 && (
        <div className="grid">
          <div className="card">
            <h2>Cours ({results.courses?.length ?? 0})</h2>
            {!results.courses || results.courses.length === 0 ? (
              <p className="muted">Aucun cours trouvé.</p>
            ) : (
              <ul className="dash-list">
                {results.courses.map((c) => (
                  <li key={c.id} className="dash-list-item">
                    <Link to="/emploi-du-temps">
                      <strong>
                        {c.course_title} ({c.course_code})
                      </strong>
                    </Link>
                    <span className="muted">
                      {c.promotion_label} · {c.slot_label} · du {formatShortDate(c.start_date)} au{" "}
                      {formatShortDate(c.end_date)} · {roomLabel(c.room || null)} · {c.teacher_name}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="card">
            <h2>Annonces ({results.announcements.length})</h2>
            {results.announcements.length === 0 ? (
              <p className="muted">Aucune annonce trouvée.</p>
            ) : (
              <ul className="dash-list">
                {results.announcements.map((a) => (
                  <li key={a.id} className="dash-list-item">
                    <Link to="/annonces">
                      <strong>{a.title}</strong>
                    </Link>
                    <span className="muted">
                      {a.category}
                      {a.published_at
                        ? ` · ${new Date(a.published_at).toLocaleDateString("fr-FR")}`
                        : ""}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="card">
            <h2>Examens et événements ({results.events.length})</h2>
            {results.events.length === 0 ? (
              <p className="muted">Aucun événement trouvé.</p>
            ) : (
              <ul className="dash-list">
                {results.events.map((ev) => (
                  <li key={ev.id} className="dash-list-item">
                    <Link to="/calendrier">
                      <strong>{ev.title}</strong>
                    </Link>
                    <span className="muted">
                      {ev.category ? `${ev.category} · ` : ""}
                      {ev.starts_at
                        ? `${new Date(ev.starts_at).toLocaleDateString("fr-FR")} · `
                        : ""}
                      {ev.location}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="card">
            <h2>Ressources ({results.resources.length})</h2>
            {results.resources.length === 0 ? (
              <p className="muted">Aucune ressource trouvée.</p>
            ) : (
              <ul className="dash-list">
                {results.resources.map((r) => (
                  <li key={r.id} className="dash-list-item">
                    <Link to="/ressources">
                      <strong>{r.title}</strong>
                    </Link>
                    <span className="muted">
                      {r.course_name}
                      {r.resource_type ? ` · ${r.resource_type}` : ""}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="card">
            <h2>Clubs ({results.clubs.length})</h2>
            {results.clubs.length === 0 ? (
              <p className="muted">Aucun club trouvé.</p>
            ) : (
              <ul className="dash-list">
                {results.clubs.map((c) => (
                  <li key={c.id} className="dash-list-item">
                    <Link to="/clubs">
                      <strong>{c.name}</strong>
                    </Link>
                    {c.category && <span className="muted">{c.category}</span>}
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="card">
            <h2>Pages utiles ({matchedPages.length})</h2>
            <ul className="dash-list">
              {matchedPages.map((p) => (
                <li key={p.to} className="dash-list-item">
                  <Link to={p.to}>
                    <strong>{p.label}</strong>
                  </Link>
                  <span className="muted">{p.hint}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {!results && !loading && !error && (
        <div className="card" style={{ marginTop: "1rem" }}>
          <h2>Accès direct aux pages du portail</h2>
          <div className="grid grid-3" style={{ marginTop: "0.75rem" }}>
            {USEFUL_PAGES.map((p) => (
              <Link key={p.to} to={p.to} className="page-shortcut">
                <strong>{p.label}</strong>
                <span className="muted" style={{ fontSize: "0.84rem" }}>
                  {p.hint}
                </span>
              </Link>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
