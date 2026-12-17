import { FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Announcement, apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";

const CATEGORIES = [
  { value: "", label: "Toutes" },
  { value: "general", label: "Général" },
  { value: "academique", label: "Académique" },
  { value: "examens", label: "Examens" },
  { value: "clubs", label: "Clubs" },
];

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("fr-FR", {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

export function AnnouncementsPage() {
  const { user, hasRole } = useAuth();
  const canPublish = hasRole("admin", "teacher", "club_manager", "delegate");

  const [category, setCategory] = useState("");
  const [items, setItems] = useState<Announcement[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [newCategory, setNewCategory] = useState("general");
  const [scope, setScope] = useState<"global" | "promotions">("global");
  const [publishing, setPublishing] = useState(false);
  const [pubMsg, setPubMsg] = useState<string | null>(null);

  function loadAnnouncements(cat: string) {
    setLoading(true);
    setError(null);
    const query = cat ? `?category=${encodeURIComponent(cat)}` : "";
    apiFetch<Announcement[]>(`/announcements${query}`)
      .then(setItems)
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Impossible de charger les annonces.");
      })
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    loadAnnouncements(category);
  }, [category]);

  async function handlePublish(e: FormEvent) {
    e.preventDefault();
    setPublishing(true);
    setError(null);
    setPubMsg(null);
    try {
      const targetPromos =
        scope === "promotions" && user?.promotion_id ? [user.promotion_id] : [];
      await apiFetch("/announcements", {
        method: "POST",
        body: JSON.stringify({
          title,
          content,
          category: newCategory,
          target_scope: scope,
          target_promotion_ids: targetPromos,
        }),
      });
      setTitle("");
      setContent("");
      setShowForm(false);
      setPubMsg("Annonce publiée avec succès.");
      loadAnnouncements(category);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible de publier l'annonce.");
    } finally {
      setPublishing(false);
    }
  }

  return (
    <section aria-labelledby="titre-annonces">
      <div className="page-header">
        <div>
          <h1 id="titre-annonces">Annonces officielles</h1>
          <p className="muted" style={{ margin: "0.25rem 0 0" }}>
            Seules les annonces générales et celles ciblant votre promotion sont affichées.
          </p>
        </div>
        {canPublish && (
          <button type="button" className="btn" onClick={() => setShowForm((s) => !s)}>
            {showForm ? "Fermer" : "Publier une annonce"}
          </button>
        )}
      </div>

      {pubMsg && (
        <div role="status" className="alert alert-success">
          {pubMsg}
        </div>
      )}

      {showForm && canPublish && (
        <form className="card" style={{ marginBottom: "1.25rem" }} onSubmit={handlePublish}>
          <h2>Nouvelle annonce officielle</h2>
          <div className="form-field">
            <label htmlFor="ann-title">Titre</label>
            <input
              id="ann-title"
              type="text"
              required
              minLength={3}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </div>
          <div className="form-field">
            <label htmlFor="ann-cat">Catégorie</label>
            <select
              id="ann-cat"
              value={newCategory}
              onChange={(e) => setNewCategory(e.target.value)}
            >
              <option value="general">Général</option>
              <option value="academique">Académique</option>
              <option value="examens">Examens</option>
              <option value="clubs">Clubs</option>
            </select>
          </div>
          <div className="form-field">
            <label htmlFor="ann-scope">Public cible</label>
            <select
              id="ann-scope"
              value={scope}
              onChange={(e) => setScope(e.target.value as "global" | "promotions")}
            >
              <option value="global">Toute l&apos;ESIH</option>
              <option value="promotions">Ma promotion uniquement</option>
            </select>
          </div>
          <div className="form-field">
            <label htmlFor="ann-content">Contenu</label>
            <textarea
              id="ann-content"
              rows={4}
              required
              minLength={5}
              value={content}
              onChange={(e) => setContent(e.target.value)}
            />
          </div>
          <button type="submit" className="btn" disabled={publishing}>
            {publishing ? "Publication…" : "Publier"}
          </button>
        </form>
      )}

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

      {loading && <p className="muted">Chargement des annonces…</p>}

      {error && (
        <div role="alert" className="alert alert-error">
          {error}{" "}
          <Link to="/connexion" style={{ marginLeft: "0.5rem" }}>
            Se connecter
          </Link>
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
        {items.map((item) => (
          <article key={item.id} className="card">
            <div style={{ marginBottom: "0.45rem" }}>
              {item.is_pinned && <span className="badge badge-accent">Épinglée</span>}
              <span className="badge badge-navy">{item.category}</span>
              <span className="badge">
                {item.target_scope === "global" ? "Toute l'ESIH" : "Ma promotion"}
              </span>
            </div>
            <h2>{item.title}</h2>
            <p style={{ whiteSpace: "pre-line", margin: "0.5rem 0" }}>{item.content}</p>
            <p className="muted" style={{ fontSize: "0.85rem", margin: 0 }}>
              Publiée le {formatDate(item.published_at)}
              {item.expires_at ? ` · Valide jusqu'au ${formatDate(item.expires_at)}` : ""}
            </p>
          </article>
        ))}
      </div>
    </section>
  );
}
