import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiFetch, NotificationList } from "@/lib/api";

export function NotificationsPage() {
  const [data, setData] = useState<NotificationList | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  function load() {
    setLoading(true);
    apiFetch<NotificationList>("/notifications")
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Erreur de chargement."))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    load();
  }, []);

  async function markRead(id: string) {
    await apiFetch(`/notifications/${id}/read`, { method: "PATCH" });
    load();
  }

  async function markAllRead() {
    await apiFetch("/notifications/read-all", { method: "POST" });
    load();
  }

  return (
    <section aria-labelledby="titre-notifications">
      <div className="page-header">
        <div>
          <h1 id="titre-notifications">Notifications</h1>
          <p className="muted" style={{ margin: "0.25rem 0 0" }}>
            {data ? `${data.unread_count} non lue(s)` : "Vos alertes du portail."}
          </p>
        </div>
        {data && data.unread_count > 0 && (
          <button type="button" className="btn btn-secondary" onClick={markAllRead}>
            Tout marquer comme lu
          </button>
        )}
      </div>

      {loading && <p className="muted">Chargement…</p>}

      {error && (
        <div role="alert" className="alert alert-error">
          {error}{" "}
          <Link to="/connexion" style={{ marginLeft: "0.5rem" }}>
            Se connecter
          </Link>
        </div>
      )}

      {!loading && !error && data && data.items.length === 0 && (
        <div className="card">
          <p className="muted" style={{ margin: 0 }}>
            Vous n&apos;avez aucune notification pour le moment.
          </p>
        </div>
      )}

      <div className="stack">
        {data?.items.map((item) => (
          <article key={item.id} className="card">
            <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem" }}>
              <strong>{item.title}</strong>
              {!item.is_read && <span className="badge badge-accent">Nouveau</span>}
            </div>
            {item.body && <p className="muted">{item.body}</p>}
            <div style={{ display: "flex", gap: "0.75rem", marginTop: "0.5rem" }}>
              {item.link && (
                <Link to={item.link} className="btn btn-secondary">
                  Ouvrir
                </Link>
              )}
              {!item.is_read && (
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => markRead(item.id)}
                >
                  Marquer comme lu
                </button>
              )}
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}

