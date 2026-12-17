import { FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import { apiFetch, GlobalSearchResult } from "@/lib/api";

export function SearchPage() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<GlobalSearchResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSearch(event: FormEvent) {
    event.preventDefault();
    if (query.trim().length < 2) return;
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<GlobalSearchResult>(
        `/search?q=${encodeURIComponent(query.trim())}`,
      );
      setResults(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur lors de la recherche.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section aria-labelledby="titre-recherche">
      <div className="page-header">
        <div>
          <h1 id="titre-recherche">Recherche</h1>
          <p className="muted" style={{ margin: "0.25rem 0 0" }}>
            Cherchez dans les annonces, événements, ressources pédagogiques et clubs.
          </p>
        </div>
      </div>

      <form
        onSubmit={handleSearch}
        style={{ display: "flex", gap: "0.5rem", marginBottom: "1.5rem", flexWrap: "wrap" }}
      >
        <input
          type="text"
          minLength={2}
          required
          aria-label="Terme de recherche"
          placeholder="Ex. examen, ARIS, algorithmique…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          style={{
            flex: "1 1 240px",
            padding: "0.6rem 0.75rem",
            border: "1px solid var(--border)",
            borderRadius: "0.375rem",
            background: "var(--bg)",
            color: "var(--text)",
          }}
        />
        <button type="submit" className="btn" disabled={loading}>
          {loading ? "Recherche…" : "Rechercher"}
        </button>
      </form>

      {error && (
        <div role="alert" className="alert alert-error">
          {error}{" "}
          <Link to="/connexion" style={{ marginLeft: "0.5rem" }}>
            Se connecter
          </Link>
        </div>
      )}

      {results && (
        <div className="grid">
          <div className="card">
            <h2>Annonces ({results.announcements.length})</h2>
            {results.announcements.length === 0 ? (
              <p className="muted">Aucun résultat.</p>
            ) : (
              <ul>
                {results.announcements.map((a) => (
                  <li key={a.id}>
                    <Link to="/annonces">{a.title}</Link>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="card">
            <h2>Événements ({results.events.length})</h2>
            {results.events.length === 0 ? (
              <p className="muted">Aucun résultat.</p>
            ) : (
              <ul>
                {results.events.map((ev) => (
                  <li key={ev.id}>
                    <Link to="/calendrier">{ev.title}</Link>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="card">
            <h2>Ressources ({results.resources.length})</h2>
            {results.resources.length === 0 ? (
              <p className="muted">Aucun résultat.</p>
            ) : (
              <ul>
                {results.resources.map((r) => (
                  <li key={r.id}>
                    <Link to="/ressources">
                      {r.title} ({r.course_name})
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="card">
            <h2>Clubs ({results.clubs.length})</h2>
            {results.clubs.length === 0 ? (
              <p className="muted">Aucun résultat.</p>
            ) : (
              <ul>
                {results.clubs.map((c) => (
                  <li key={c.id}>
                    <Link to="/clubs">{c.name}</Link>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
    </section>
  );
}

