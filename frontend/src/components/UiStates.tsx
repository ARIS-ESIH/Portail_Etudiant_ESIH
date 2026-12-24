import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

export function SkeletonCards({ count = 3 }: { count?: number }) {
  return (
    <div className="grid" role="status" aria-busy="true" aria-live="polite">
      <span className="sr-only">Chargement des informations en cours…</span>
      {Array.from({ length: count }).map((_, idx) => (
        <div key={idx} className="card skeleton-card" aria-hidden="true">
          <div className="skeleton-line skeleton-pill" />
          <div className="skeleton-line skeleton-title" />
          <div className="skeleton-line" />
          <div className="skeleton-line skeleton-short" />
        </div>
      ))}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  actionLabel,
  actionTo,
  onAction,
}: {
  title: string;
  description: string;
  actionLabel?: string;
  actionTo?: string;
  onAction?: () => void;
}) {
  return (
    <div className="card empty-state" role="status">
      <h2 className="empty-state-title">{title}</h2>
      <p className="muted" style={{ margin: "0.35rem 0 0", maxWidth: "56ch" }}>
        {description}
      </p>
      {actionLabel && actionTo && (
        <div style={{ marginTop: "0.9rem" }}>
          <Link to={actionTo} className="btn btn-secondary">
            {actionLabel}
          </Link>
        </div>
      )}
      {actionLabel && !actionTo && onAction && (
        <div style={{ marginTop: "0.9rem" }}>
          <button type="button" className="btn btn-secondary" onClick={onAction}>
            {actionLabel}
          </button>
        </div>
      )}
    </div>
  );
}

export function ErrorState({
  message,
  onRetry,
  showLoginLink = false,
}: {
  message: string;
  onRetry?: () => void;
  showLoginLink?: boolean;
}) {
  return (
    <div role="alert" className="alert alert-error error-state">
      <div>
        <strong>Impossible d&apos;afficher ces informations.</strong>
        <p style={{ margin: "0.25rem 0 0" }}>{message}</p>
      </div>
      <div className="error-state-actions">
        {onRetry && (
          <button type="button" className="btn btn-secondary" onClick={onRetry}>
            Réessayer
          </button>
        )}
        {showLoginLink && (
          <Link to="/connexion" className="btn">
            Se connecter
          </Link>
        )}
      </div>
    </div>
  );
}

export function OfflineBanner() {
  const [offline, setOffline] = useState(() =>
    typeof navigator !== "undefined" ? !navigator.onLine : false,
  );

  useEffect(() => {
    const goOffline = () => setOffline(true);
    const goOnline = () => setOffline(false);
    window.addEventListener("offline", goOffline);
    window.addEventListener("online", goOnline);
    return () => {
      window.removeEventListener("offline", goOffline);
      window.removeEventListener("online", goOnline);
    };
  }, []);

  if (!offline) return null;

  return (
    <div className="offline-banner" role="status" aria-live="polite">
      <div className="container offline-banner-inner">
        <span>
          <strong>Mode hors ligne</strong> — Les informations affichées peuvent ne pas être à jour.
        </span>
        <button
          type="button"
          className="btn-inline-light"
          onClick={() => window.location.reload()}
        >
          Réessayer
        </button>
      </div>
    </div>
  );
}

