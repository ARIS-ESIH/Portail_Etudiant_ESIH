import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { EmptyState, ErrorState, SkeletonCards } from "@/components/UiStates";
import { apiFetch, NotificationList } from "@/lib/api";

const TYPE_LABELS: Record<string, { label: string; tone: string }> = {
  announcement: { label: "Annonce officielle", tone: "badge-navy" },
  timetable: { label: "Emploi du temps", tone: "badge-warn" },
  event: { label: "Examen / Événement", tone: "badge-accent" },
  club: { label: "Club", tone: "" },
  resource: { label: "Ressource", tone: "badge-success" },
};

export function NotificationsPage() {
  const [data, setData] = useState<NotificationList | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    apiFetch<NotificationList>("/notifications")
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Erreur de chargement."))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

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
            {data ? `${data.unread_count} alerte(s) non lue(s)` : "Vos alertes prioritaires ESIH."}
          </p>
        </div>
        {data && data.unread_count > 0 && (
          <button type="button" className="btn btn-secondary" onClick={markAllRead}>
            Tout marquer comme lu
          </button>
        )}
      </div>

      {loading && <SkeletonCards count={3} />}

      {error && (
        <ErrorState
          message={error}
          onRetry={load}
          showLoginLink={error.toLowerCase().includes("authentification")}
        />
      )}

      {!loading && !error && data && data.items.length === 0 && (
        <EmptyState
          title="Vous êtes à jour"
          description="Aucune notification pour le moment. Les annonces importantes et changements d'horaire apparaîtront ici."
          actionLabel="Voir les annonces"
          actionTo="/annonces"
        />
      )}

      <div className="stack">
        {data?.items.map((item) => {
          const meta = TYPE_LABELS[item.notification_type] ?? {
            label: item.notification_type,
            tone: "",
          };
          return (
            <article
              key={item.id}
              className={`card notification-card ${!item.is_read ? "notification-unread" : ""}`}
            >
              <div className="notification-meta">
                <div>
                  <span className={`badge ${meta.tone}`}>{meta.label}</span>
                  {!item.is_read && <span className="badge badge-accent">Non lu</span>}
                </div>
                <time className="muted" style={{ fontSize: "0.82rem" }}>
                  {new Date(item.created_at).toLocaleDateString("fr-FR", {
                    day: "numeric",
                    month: "short",
                    hour: "2-digit",
                    minute: "2-digit",
                  })}
                </time>
              </div>
              <h2 style={{ margin: "0.45rem 0 0.25rem" }}>{item.title}</h2>
              {item.body && (
                <p className="muted" style={{ margin: 0 }}>
                  {item.body}
                </p>
              )}
              <div style={{ display: "flex", gap: "0.65rem", marginTop: "0.85rem", flexWrap: "wrap" }}>
                {item.link && (
                  <Link to={item.link} className="btn btn-navy">
                    Ouvrir
                  </Link>
                )}
                {!item.is_read && (
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => void markRead(item.id)}
                  >
                    Marquer comme lu
                  </button>
                )}
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
