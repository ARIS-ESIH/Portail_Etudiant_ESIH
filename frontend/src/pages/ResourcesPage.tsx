import { FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { API_BASE_URL, apiFetch, PedagogicalResource } from "@/lib/api";
import { useAuth } from "@/lib/auth";

const TYPE_LABELS: Record<string, string> = {
  slides: "Support de cours",
  exam: "Ancien sujet",
  link: "Lien utile",
  other: "Autre",
};

export function ResourcesPage() {
  const { hasRole } = useAuth();
  const canValidate = hasRole("admin", "teacher");
  const [courseFilter, setCourseFilter] = useState("");
  const [items, setItems] = useState<PedagogicalResource[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState("");
  const [courseName, setCourseName] = useState("");
  const [resourceType, setResourceType] = useState("slides");
  const [externalUrl, setExternalUrl] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [submitMsg, setSubmitMsg] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  function loadResources(course: string) {
    setLoading(true);
    setError(null);
    const query = course.trim() ? `?course_name=${encodeURIComponent(course.trim())}` : "";
    apiFetch<PedagogicalResource[]>(`/resources${query}`)
      .then(setItems)
      .catch((err) => setError(err instanceof Error ? err.message : "Erreur de chargement."))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    loadResources("");
  }, []);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setSubmitMsg(null);
    setError(null);
    try {
      if (file) {
        const form = new FormData();
        form.append("title", title);
        form.append("course_name", courseName);
        form.append("resource_type", resourceType);
        form.append("file", file);
        await apiFetch<PedagogicalResource>("/resources/upload", {
          method: "POST",
          body: form,
        });
      } else {
        await apiFetch<PedagogicalResource>("/resources/link", {
          method: "POST",
          body: JSON.stringify({
            title,
            course_name: courseName,
            resource_type: resourceType,
            external_url: externalUrl,
          }),
        });
      }
      setTitle("");
      setCourseName("");
      setExternalUrl("");
      setFile(null);
      setShowForm(false);
      setSubmitMsg("Ressource soumise avec succès.");
      loadResources(courseFilter);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Échec de l'envoi.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section aria-labelledby="titre-ressources">
      <div className="page-header">
        <div>
          <h1 id="titre-ressources">Ressources pédagogiques</h1>
          <p className="muted" style={{ margin: "0.25rem 0 0" }}>
            Supports de cours, anciens sujets d&apos;examen et liens validés par les enseignants.
          </p>
        </div>
        <button type="button" className="btn" onClick={() => setShowForm((s) => !s)}>
          {showForm ? "Fermer le formulaire" : "Déposer une ressource"}
        </button>
      </div>

      {submitMsg && (
        <div role="status" className="alert alert-success">
          {submitMsg}
        </div>
      )}

      {showForm && (
        <form className="card" style={{ marginBottom: "1.25rem" }} onSubmit={handleSubmit}>
          <h2>Proposer une ressource</h2>
          <div className="form-field">
            <label htmlFor="res-title">Titre</label>
            <input
              id="res-title"
              type="text"
              required
              minLength={3}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </div>
          <div className="form-field">
            <label htmlFor="res-course">Cours / Matière</label>
            <input
              id="res-course"
              type="text"
              required
              minLength={2}
              placeholder="Ex. Algorithmique, Bases de données"
              value={courseName}
              onChange={(e) => setCourseName(e.target.value)}
            />
          </div>
          <div className="form-field">
            <label htmlFor="res-type">Type</label>
            <select
              id="res-type"
              value={resourceType}
              onChange={(e) => setResourceType(e.target.value)}
            >
              <option value="slides">Support de cours</option>
              <option value="exam">Ancien sujet d&apos;examen</option>
              <option value="link">Lien externe</option>
              <option value="other">Autre</option>
            </select>
          </div>
          <div className="form-field">
            <label htmlFor="res-file">Fichier (PDF, PPTX, DOCX, ZIP — 10 Mo max)</label>
            <input
              id="res-file"
              type="file"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </div>
          {!file && (
            <div className="form-field">
              <label htmlFor="res-url">Ou lien externe (https://...)</label>
              <input
                id="res-url"
                type="text"
                required={!file}
                placeholder="https://..."
                value={externalUrl}
                onChange={(e) => setExternalUrl(e.target.value)}
              />
            </div>
          )}
          <button type="submit" className="btn" disabled={submitting}>
            {submitting ? "Envoi…" : "Soumettre"}
          </button>
        </form>
      )}

      <form
        style={{ display: "flex", gap: "0.5rem", marginBottom: "1.25rem", flexWrap: "wrap" }}
        onSubmit={(e) => {
          e.preventDefault();
          loadResources(courseFilter);
        }}
      >
        <input
          type="text"
          aria-label="Filtrer par cours"
          placeholder="Filtrer par cours (ex. Algorithmique)…"
          value={courseFilter}
          onChange={(e) => setCourseFilter(e.target.value)}
          style={{
            flex: "1 1 220px",
            padding: "0.55rem 0.75rem",
            border: "1px solid var(--border)",
            borderRadius: "0.375rem",
            background: "var(--bg)",
            color: "var(--text)",
          }}
        />
        <button type="submit" className="btn btn-secondary">
          Filtrer
        </button>
      </form>

      {loading && <p className="muted">Chargement des ressources…</p>}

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
            Aucune ressource disponible pour ce filtre.
          </p>
        </div>
      )}

      <div className="stack">
        {items.map((item) => (
          <article key={item.id} className="card">
            <div style={{ marginBottom: "0.4rem" }}>
              <span className="badge badge-accent">
                {TYPE_LABELS[item.resource_type] ?? item.resource_type}
              </span>
              <span className="badge">{item.course_name}</span>
              {item.validation_status === "pending" && (
                <span className="badge">En attente de validation</span>
              )}
            </div>
            <h2>{item.title}</h2>
            <div style={{ marginTop: "0.65rem", display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
              {item.original_filename ? (
                <a
                  href={`${API_BASE_URL}/resources/${item.id}/download`}
                  className="btn btn-secondary"
                >
                  Télécharger ({item.original_filename})
                </a>
              ) : item.external_url ? (
                <a
                  href={item.external_url}
                  target="_blank"
                  rel="noreferrer"
                  className="btn btn-secondary"
                >
                  Ouvrir le lien externe
                </a>
              ) : null}
              {canValidate && item.validation_status === "pending" && (
                <>
                  <button
                    type="button"
                    className="btn"
                    onClick={async () => {
                      await apiFetch(`/resources/${item.id}/validate`, {
                        method: "PATCH",
                        body: JSON.stringify({ status: "approved" }),
                      });
                      loadResources(courseFilter);
                    }}
                  >
                    Valider
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={async () => {
                      await apiFetch(`/resources/${item.id}/validate`, {
                        method: "PATCH",
                        body: JSON.stringify({ status: "rejected" }),
                      });
                      loadResources(courseFilter);
                    }}
                  >
                    Rejeter
                  </button>
                </>
              )}
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}

