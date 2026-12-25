import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Announcement, apiFetch, Promotion } from "@/lib/api";
import { useAuth } from "@/lib/auth";

const CATEGORIES = [
  { value: "", label: "Toutes" },
  { value: "general", label: "Général" },
  { value: "academique", label: "Académique" },
  { value: "examens", label: "Examens" },
  { value: "clubs", label: "Clubs" },
];
const CATEGORY_LABELS: Record<string, string> = Object.fromEntries(
  CATEGORIES.filter((c) => c.value).map((c) => [c.value, c.label]),
);

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" });
}

type Scope = "global" | "promotions" | "club" | "own";

interface Draft {
  title: string;
  content: string;
  category: string;
  isPinned: boolean;
}

const EMPTY_DRAFT: Draft = { title: "", content: "", category: "general", isPinned: false };

/** Champs communs à la publication et à la modification d'une annonce. */
function AnnouncementFields({
  idPrefix,
  draft,
  onChange,
  canPin,
}: {
  idPrefix: string;
  draft: Draft;
  onChange: (d: Draft) => void;
  canPin: boolean;
}) {
  return (
    <>
      <div className="form-field">
        <label htmlFor={`${idPrefix}-title`}>Titre</label>
        <input
          id={`${idPrefix}-title`}
          type="text"
          required
          minLength={3}
          maxLength={180}
          value={draft.title}
          onChange={(e) => onChange({ ...draft, title: e.target.value })}
        />
      </div>
      <div className="form-field">
        <label htmlFor={`${idPrefix}-cat`}>Catégorie</label>
        <select
          id={`${idPrefix}-cat`}
          value={draft.category}
          onChange={(e) => onChange({ ...draft, category: e.target.value })}
        >
          {CATEGORIES.filter((c) => c.value).map((c) => (
            <option key={c.value} value={c.value}>
              {c.label}
            </option>
          ))}
        </select>
      </div>
      <div className="form-field">
        <label htmlFor={`${idPrefix}-content`}>Contenu</label>
        <textarea
          id={`${idPrefix}-content`}
          rows={5}
          required
          minLength={5}
          value={draft.content}
          onChange={(e) => onChange({ ...draft, content: e.target.value })}
        />
      </div>
      {canPin && (
        <label className="checkbox-field">
          <input
            type="checkbox"
            checked={draft.isPinned}
            onChange={(e) => onChange({ ...draft, isPinned: e.target.checked })}
          />
          Épingler en haut de la liste
        </label>
      )}
    </>
  );
}

export function AnnouncementsPage() {
  const { user, hasRole } = useAuth();
  const isAdmin = hasRole("admin");
  const canPublish = hasRole("admin", "teacher", "club_manager", "delegate");
  // Publics autorisés selon la matrice RBAC (les rôles se cumulent)
  const scopeOptions = useMemo(() => {
    const opts: { value: Scope; label: string }[] = [];
    if (hasRole("admin")) {
      opts.push({ value: "global", label: "Toute l'ESIH" }, { value: "promotions", label: "Des classes précises" });
    } else {
      if (hasRole("teacher")) opts.push({ value: "promotions", label: "Les classes où j'enseigne" });
      if (hasRole("delegate") && user?.promotion_id) opts.push({ value: "own", label: "Ma classe (délégué)" });
      if (hasRole("club_manager")) opts.push({ value: "club", label: "Annonce de mon club (visible par tous)" });
    }
    return opts;
  }, [hasRole, user?.promotion_id]);

  const [category, setCategory] = useState("");
  const [showArchived, setShowArchived] = useState(false);
  const [items, setItems] = useState<Announcement[]>([]);
  const [promotions, setPromotions] = useState<Promotion[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [showForm, setShowForm] = useState(false);
  const [draft, setDraft] = useState<Draft>(EMPTY_DRAFT);
  const [scope, setScope] = useState<Scope>("global");
  const [targets, setTargets] = useState<string[]>([]);
  const [publishing, setPublishing] = useState(false);

  const [editingId, setEditingId] = useState<string | null>(null);
  const [editDraft, setEditDraft] = useState<Draft>(EMPTY_DRAFT);
  const [busyId, setBusyId] = useState<string | null>(null);

  const promoLabels = useMemo(() => Object.fromEntries(promotions.map((p) => [p.id, p.label])), [promotions]);

  const loadAnnouncements = useCallback(() => {
    setLoading(true);
    setError(null);
    const params = new URLSearchParams();
    if (category) params.set("category", category);
    if (isAdmin && showArchived) params.set("include_archived", "true");
    const query = params.toString() ? `?${params}` : "";
    apiFetch<Announcement[]>(`/announcements${query}`)
      .then(setItems)
      .catch((err) => setError(err instanceof Error ? err.message : "Impossible de charger les annonces."))
      .finally(() => setLoading(false));
  }, [category, isAdmin, showArchived]);

  useEffect(() => {
    loadAnnouncements();
  }, [loadAnnouncements]);

  useEffect(() => {
    if (!canPublish) return;
    apiFetch<Promotion[]>("/users/promotions")
      .then(setPromotions)
      .catch(() => setPromotions([]));
  }, [canPublish]);

  useEffect(() => {
    if (scopeOptions.length && !scopeOptions.some((o) => o.value === scope)) setScope(scopeOptions[0].value);
  }, [scopeOptions, scope]);

  function canManage(item: Announcement): boolean {
    return isAdmin || (canPublish && item.author_id === user?.id);
  }

  function targetLabel(item: Announcement): string {
    if (item.target_scope === "global") return "Toute l'ESIH";
    if (item.target_scope === "club") return "Annonce de club";
    const labels = item.target_promotion_ids.map((id) => promoLabels[id]).filter(Boolean);
    return labels.length ? labels.join(", ") : "Classes ciblées";
  }

  async function handlePublish(e: FormEvent) {
    e.preventDefault();
    setPublishing(true);
    setError(null);
    setNotice(null);
    try {
      let targetPromos: string[] = [];
      if (scope === "own") targetPromos = user?.promotion_id ? [user.promotion_id] : [];
      if (scope === "promotions") {
        targetPromos = targets;
        if (targetPromos.length === 0) throw new Error("Choisissez au moins une classe.");
      }
      await apiFetch("/announcements", {
        method: "POST",
        body: JSON.stringify({
          title: draft.title,
          content: draft.content,
          category: draft.category,
          target_scope: scope === "own" ? "promotions" : scope,
          target_promotion_ids: targetPromos,
          is_pinned: isAdmin && draft.isPinned,
        }),
      });
      setDraft(EMPTY_DRAFT);
      setTargets([]);
      setShowForm(false);
      setNotice("Annonce publiée.");
      loadAnnouncements();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible de publier l'annonce.");
    } finally {
      setPublishing(false);
    }
  }

  function startEdit(item: Announcement) {
    setEditingId(item.id);
    setEditDraft({ title: item.title, content: item.content, category: item.category, isPinned: item.is_pinned });
    setNotice(null);
  }

  async function saveEdit(e: FormEvent, item: Announcement) {
    e.preventDefault();
    setBusyId(item.id);
    setError(null);
    try {
      await apiFetch(`/announcements/${item.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          title: editDraft.title,
          content: editDraft.content,
          category: editDraft.category,
          ...(isAdmin ? { is_pinned: editDraft.isPinned } : {}),
        }),
      });
      setEditingId(null);
      setNotice("Annonce modifiée.");
      loadAnnouncements();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible de modifier l'annonce.");
    } finally {
      setBusyId(null);
    }
  }

  async function archive(item: Announcement) {
    if (!window.confirm(`Archiver l'annonce « ${item.title} » ? Elle ne sera plus visible par les étudiants.`)) return;
    setBusyId(item.id);
    setError(null);
    try {
      await apiFetch(`/announcements/${item.id}`, { method: "DELETE" });
      setNotice("Annonce archivée. Elle reste consultable dans les archives et dans le journal d'audit.");
      loadAnnouncements();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible d'archiver l'annonce.");
    } finally {
      setBusyId(null);
    }
  }

  async function restore(item: Announcement) {
    setBusyId(item.id);
    setError(null);
    try {
      await apiFetch(`/announcements/${item.id}`, { method: "PATCH", body: JSON.stringify({ status: "published" }) });
      setNotice("Annonce rétablie.");
      loadAnnouncements();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible de rétablir l'annonce.");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section aria-labelledby="titre-annonces">
      <div className="page-header">
        <div>
          <h1 id="titre-annonces">Annonces officielles</h1>
          <p className="muted" style={{ margin: "0.25rem 0 0" }}>
            {isAdmin
              ? "En tant qu'administrateur, vous voyez toutes les annonces, quelle que soit la classe ciblée."
              : "Seules les annonces générales et celles ciblant votre classe sont affichées."}
          </p>
        </div>
        {canPublish && (
          <button type="button" className="btn" onClick={() => setShowForm((s) => !s)}>
            {showForm ? "Fermer" : "Publier une annonce"}
          </button>
        )}
      </div>

      {notice && (
        <div role="status" className="alert alert-success">
          {notice}
        </div>
      )}

      {showForm && canPublish && (
        <form className="card" style={{ marginBottom: "1.25rem" }} onSubmit={handlePublish}>
          <h2>Nouvelle annonce officielle</h2>
          <AnnouncementFields idPrefix="ann" draft={draft} onChange={setDraft} canPin={isAdmin} />
          <div className="form-field">
            <label htmlFor="ann-scope">Public cible</label>
            {scopeOptions.length === 1 ? (
              <p className="muted" id="ann-scope" style={{ margin: 0 }}>
                {scopeOptions[0].label}
              </p>
            ) : (
              <select id="ann-scope" value={scope} onChange={(e) => setScope(e.target.value as Scope)}>
                {scopeOptions.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            )}
          </div>
          {scope === "promotions" && (
            <fieldset className="form-field checkbox-group">
              <legend>Classes concernées</legend>
              {promotions.map((p) => (
                <label key={p.id} className="checkbox-field">
                  <input
                    type="checkbox"
                    checked={targets.includes(p.id)}
                    onChange={(e) =>
                      setTargets((prev) => (e.target.checked ? [...prev, p.id] : prev.filter((id) => id !== p.id)))
                    }
                  />
                  {p.label}
                </label>
              ))}
            </fieldset>
          )}
          <button type="submit" className="btn" disabled={publishing}>
            {publishing ? "Publication…" : "Publier"}
          </button>
        </form>
      )}

      <div className="announcements-toolbar">
        <div className="tabs" role="tablist" aria-label="Filtrer par catégorie">
          {CATEGORIES.map((cat) => (
            <button
              key={cat.value}
              type="button"
              role="tab"
              aria-selected={category === cat.value}
              className={`tab-btn${category === cat.value ? " active" : ""}`}
              onClick={() => setCategory(cat.value)}
            >
              {cat.label}
            </button>
          ))}
        </div>
        {isAdmin && (
          <label className="checkbox-field">
            <input type="checkbox" checked={showArchived} onChange={(e) => setShowArchived(e.target.checked)} />
            Afficher les annonces archivées
          </label>
        )}
      </div>

      {loading && <p className="muted">Chargement des annonces…</p>}

      {error && (
        <div role="alert" className="alert alert-error">
          {error}
          {!user && (
            <Link to="/connexion" style={{ marginLeft: "0.5rem" }}>
              Se connecter
            </Link>
          )}
        </div>
      )}

      {!loading && !error && items.length === 0 && (
        <div className="card">
          <p className="muted" style={{ margin: 0 }}>
            Aucune annonce publiée pour le moment.
          </p>
        </div>
      )}

      <div className="stack">
        {items.map((item) => {
          const archived = item.status === "archived";
          return (
            <article key={item.id} className={`card${archived ? " announcement-archived" : ""}`}>
              {editingId === item.id ? (
                <form onSubmit={(e) => saveEdit(e, item)}>
                  <h2>Modifier l&apos;annonce</h2>
                  <AnnouncementFields
                    idPrefix={`edit-${item.id}`}
                    draft={editDraft}
                    onChange={setEditDraft}
                    canPin={isAdmin}
                  />
                  <div className="announcement-actions">
                    <button type="submit" className="btn" disabled={busyId === item.id}>
                      {busyId === item.id ? "Enregistrement…" : "Enregistrer"}
                    </button>
                    <button type="button" className="btn btn-secondary" onClick={() => setEditingId(null)}>
                      Annuler
                    </button>
                  </div>
                </form>
              ) : (
                <>
                  <div style={{ marginBottom: "0.45rem" }}>
                    {archived && <span className="badge">Archivée</span>}
                    {item.is_pinned && <span className="badge badge-accent">Épinglée</span>}
                    <span className="badge badge-navy">{CATEGORY_LABELS[item.category] ?? item.category}</span>
                    <span className="badge">{targetLabel(item)}</span>
                  </div>
                  <h2>{item.title}</h2>
                  <p style={{ whiteSpace: "pre-line", margin: "0.5rem 0" }}>{item.content}</p>
                  <p className="muted" style={{ fontSize: "0.85rem", margin: 0 }}>
                    Publiée le {formatDate(item.published_at)}
                    {item.expires_at ? ` · Valide jusqu'au ${formatDate(item.expires_at)}` : ""}
                  </p>
                  {canManage(item) && (
                    <div className="announcement-actions">
                      {archived ? (
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          disabled={busyId === item.id}
                          onClick={() => restore(item)}
                        >
                          Rétablir
                        </button>
                      ) : (
                        <>
                          <button type="button" className="btn btn-secondary btn-sm" onClick={() => startEdit(item)}>
                            Modifier
                          </button>
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm btn-danger-text"
                            disabled={busyId === item.id}
                            onClick={() => archive(item)}
                          >
                            Archiver
                          </button>
                        </>
                      )}
                    </div>
                  )}
                </>
              )}
            </article>
          );
        })}
      </div>
    </section>
  );
}
