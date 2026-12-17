import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiFetch, Club } from "@/lib/api";

export function ClubsPage() {
  const [clubs, setClubs] = useState<Club[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [joiningId, setJoiningId] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<Club[]>("/clubs")
      .then(setClubs)
      .catch((err) => setError(err instanceof Error ? err.message : "Erreur de chargement."))
      .finally(() => setLoading(false));
  }, []);

  async function handleJoin(club: Club) {
    setJoiningId(club.id);
    setStatusMsg(null);
    setError(null);
    try {
      await apiFetch(`/clubs/${club.id}/join`, {
        method: "POST",
        body: JSON.stringify({ motivation: "Demande d'adhésion depuis le Portail Étudiant." }),
      });
      setStatusMsg(`Demande d'adhésion envoyée au club ${club.name}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible d'envoyer la demande.");
    } finally {
      setJoiningId(null);
    }
  }

  return (
    <section aria-labelledby="titre-clubs">
      <div className="page-header">
        <div>
          <h1 id="titre-clubs">Clubs et activités</h1>
          <p className="muted" style={{ margin: "0.25rem 0 0" }}>
            Découvrez les clubs actifs de l&apos;ESIH et rejoignez leurs équipes.
          </p>
        </div>
      </div>

      {statusMsg && (
        <div role="status" className="alert alert-success">
          {statusMsg}
        </div>
      )}

      {loading && <p className="muted">Chargement de l&apos;annuaire des clubs…</p>}

      {error && (
        <div role="alert" className="alert alert-error">
          {error}{" "}
          <Link to="/connexion" style={{ marginLeft: "0.5rem" }}>
            Se connecter
          </Link>
        </div>
      )}

      {!loading && !error && clubs.length === 0 && (
        <div className="card">
          <p className="muted" style={{ margin: 0 }}>
            Aucun club enregistré pour le moment.
          </p>
        </div>
      )}

      <div className="grid">
        {clubs.map((club) => (
          <article key={club.id} className="card">
            <span className="badge">{club.category}</span>
            <h2 style={{ marginTop: "0.45rem" }}>{club.name}</h2>
            <p className="muted" style={{ marginBottom: "1rem" }}>
              {club.description}
            </p>
            <button
              type="button"
              className="btn btn-secondary"
              disabled={joiningId === club.id}
              onClick={() => handleJoin(club)}
            >
              {joiningId === club.id ? "Envoi…" : "Demander à adhérer"}
            </button>
          </article>
        ))}
      </div>
    </section>
  );
}

