import { FormEvent, useEffect, useState } from "react";
import { apiFetch, roleLabel } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface AdminUser {
  id: string;
  email: string;
  display_name: string;
  status: string;
  roles: string[];
  totp_enabled: boolean;
}

interface Promotion {
  id: string;
  label: string;
  academic_year: string;
  room: string | null;
}

interface FeedbackItem {
  id: string;
  category: string;
  message: string;
  page_url: string;
  status: string;
  created_at: string;
}

interface AuditLogItem {
  id: string;
  actor_id: string | null;
  action: string;
  target_type: string;
  target_id: string | null;
  ip_truncated: string | null;
  created_at: string;
}

export function AdminPage() {
  const { hasRole } = useAuth();
  const [tab, setTab] = useState<"users" | "csv" | "feedbacks" | "audit">("users");
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [promotions, setPromotions] = useState<Promotion[]>([]);
  const [feedbacks, setFeedbacks] = useState<FeedbackItem[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [selectedPromo, setSelectedPromo] = useState("");
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [classRoom, setClassRoom] = useState("");
  const [importing, setImporting] = useState(false);

  async function loadAll() {
    setError(null);
    try {
      const [u, p, f, a] = await Promise.all([
        apiFetch<AdminUser[]>("/admin/users"),
        apiFetch<Promotion[]>("/users/promotions"),
        apiFetch<FeedbackItem[]>("/admin/feedbacks"),
        apiFetch<{ items: AuditLogItem[] }>("/audit/logs?limit=50"),
      ]);
      setUsers(u);
      setPromotions(p);
      if (p.length > 0 && !selectedPromo) {
        setSelectedPromo(p[0].id);
        setClassRoom(p[0].room ?? "");
      }
      setFeedbacks(f);
      setAuditLogs(a.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Accès administrateur requis.");
    }
  }

  useEffect(() => {
    if (hasRole("admin")) {
      void loadAll();
    }
  }, [hasRole]);

  async function toggleUserStatus(user: AdminUser) {
    setMessage(null);
    setError(null);
    const nextStatus = user.status === "active" ? "disabled" : "active";
    try {
      await apiFetch(`/admin/users/${user.id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status: nextStatus }),
      });
      setMessage(`Statut de ${user.email} mis à jour (${nextStatus}).`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur de mise à jour.");
    }
  }

  async function handleCsvImport(e: FormEvent) {
    e.preventDefault();
    if (!csvFile || !selectedPromo) return;
    setImporting(true);
    setMessage(null);
    setError(null);
    try {
      const form = new FormData();
      form.append("promotion_id", selectedPromo);
      form.append("room", classRoom.trim());
      form.append("replace_existing", "true");
      form.append("file", csvFile);
      const res = await apiFetch<{ imported_count: number }>("/timetable/import-csv", {
        method: "POST",
        body: form,
      });
      setMessage(`${res.imported_count} matière(s) importée(s) : le planning de la classe a été remplacé.`);
      setCsvFile(null);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Échec de l'import CSV.");
    } finally {
      setImporting(false);
    }
  }

  async function updateFeedbackStatus(id: string, status: string) {
    try {
      await apiFetch(`/admin/feedbacks/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur.");
    }
  }

  if (!hasRole("admin")) {
    return (
      <section className="card">
        <h1>Accès réservé aux administrateurs</h1>
        <p className="muted">
          Cette section est protégée par contrôle d&apos;accès serveur (RBAC) et double
          authentification (2FA).
        </p>
      </section>
    );
  }

  return (
    <section aria-labelledby="titre-admin">
      <div className="page-header">
        <div>
          <h1 id="titre-admin">Administration du portail</h1>
          <p className="muted" style={{ margin: "0.25rem 0 0" }}>
            Comptes, rôles, import CSV des emplois du temps, retours étudiants et journal d&apos;audit.
          </p>
        </div>
      </div>

      {error && (
        <div role="alert" className="alert alert-error">
          {error}
        </div>
      )}
      {message && (
        <div role="status" className="alert alert-success">
          {message}
        </div>
      )}

      <div className="tabs" role="tablist">
        <button
          type="button"
          className={`tab-btn${tab === "users" ? " active" : ""}`}
          onClick={() => setTab("users")}
        >
          Comptes ({users.length})
        </button>
        <button
          type="button"
          className={`tab-btn${tab === "csv" ? " active" : ""}`}
          onClick={() => setTab("csv")}
        >
          Planning intensif (CSV)
        </button>
        <button
          type="button"
          className={`tab-btn${tab === "feedbacks" ? " active" : ""}`}
          onClick={() => setTab("feedbacks")}
        >
          Retours ({feedbacks.length})
        </button>
        <button
          type="button"
          className={`tab-btn${tab === "audit" ? " active" : ""}`}
          onClick={() => setTab("audit")}
        >
          Journal d&apos;audit ({auditLogs.length})
        </button>
      </div>

      {tab === "users" && (
        <div className="card table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Nom</th>
                <th>Email</th>
                <th>Rôles</th>
                <th>Statut</th>
                <th>2FA</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <td>{u.display_name}</td>
                  <td>{u.email}</td>
                  <td>
                    {u.roles.map((r) => (
                      <span key={r} className="badge">
                        {roleLabel(r)}
                      </span>
                    ))}
                  </td>
                  <td>{u.status}</td>
                  <td>{u.totp_enabled ? "Oui" : "Non"}</td>
                  <td>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => toggleUserStatus(u)}
                    >
                      {u.status === "active" ? "Désactiver" : "Activer"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "csv" && (
        <form className="card" style={{ maxWidth: "560px" }} onSubmit={handleCsvImport}>
          <h2>Importer le planning intensif d&apos;une classe (CSV)</h2>
          <p className="muted" style={{ fontSize: "0.88rem" }}>
            Une ligne par matière. Colonnes :{" "}
            <code>course_code,course_title,teacher_name,start_date,hours,slot</code> — facultatives :{" "}
            <code>intra_mode,final_room,change_note</code>.
          </p>
          <ul className="muted" style={{ fontSize: "0.85rem", margin: "0 0 1rem", paddingLeft: "1.1rem" }}>
            <li>
              <code>start_date</code> : lundi de début (AAAA-MM-JJ) ; <code>hours</code> : 30 (2 semaines) ou
              60 (4 semaines).
            </li>
            <li>
              <code>slot</code> : <code>matin</code> (8 h – 11 h) ou <code>midi</code> (11 h – 14 h), fixe pour
              tout le bloc.
            </li>
            <li>
              <code>intra_mode</code> : <code>examen</code> (par défaut) ou <code>devoir</code> (à rendre le lundi
              suivant). Le final a lieu le dernier vendredi.
            </li>
          </ul>
          <pre className="muted" style={{ fontSize: "0.78rem", overflowX: "auto" }}>
            {"course_code,course_title,teacher_name,start_date,hours,slot,intra_mode\n"}
            {"INF101,Algorithmique,Prof. Marie Joseph,2027-01-04,30,matin,examen\n"}
            {"MAT101,Mathématiques Discrètes,Prof. Luc Pierre,2027-01-04,30,midi,devoir"}
          </pre>
          <div className="form-field">
            <label htmlFor="csv-promo">Classe</label>
            <select
              id="csv-promo"
              required
              value={selectedPromo}
              onChange={(e) => {
                setSelectedPromo(e.target.value);
                setClassRoom(promotions.find((p) => p.id === e.target.value)?.room ?? "");
              }}
            >
              {promotions.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.label} ({p.academic_year})
                </option>
              ))}
            </select>
          </div>
          <div className="form-field">
            <label htmlFor="csv-room">Salle attitrée de la classe</label>
            <input
              id="csv-room"
              type="text"
              placeholder="ex. Salle 101"
              value={classRoom}
              onChange={(e) => setClassRoom(e.target.value)}
            />
          </div>
          <div className="form-field">
            <label htmlFor="csv-file">Fichier CSV (UTF-8, 2 Mo max)</label>
            <input
              id="csv-file"
              type="file"
              accept=".csv,text/csv"
              required
              onChange={(e) => setCsvFile(e.target.files?.[0] ?? null)}
            />
          </div>
          <button type="submit" className="btn" disabled={importing}>
            {importing ? "Import en cours…" : "Importer le planning"}
          </button>
        </form>
      )}

      {tab === "feedbacks" && (
        <div className="stack">
          {feedbacks.length === 0 ? (
            <div className="card">
              <p className="muted" style={{ margin: 0 }}>
                Aucun retour d&apos;expérience reçu.
              </p>
            </div>
          ) : (
            feedbacks.map((fb) => (
              <article key={fb.id} className="card">
                <div style={{ marginBottom: "0.4rem" }}>
                  <span className="badge badge-navy">{fb.category}</span>
                  <span className="badge">{fb.status}</span>
                  <span className="badge">{fb.page_url}</span>
                </div>
                <p style={{ margin: "0.35rem 0 0.75rem" }}>{fb.message}</p>
                <div style={{ display: "flex", gap: "0.5rem" }}>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => updateFeedbackStatus(fb.id, "triaged")}
                  >
                    Marquer en cours
                  </button>
                  <button
                    type="button"
                    className="btn"
                    onClick={() => updateFeedbackStatus(fb.id, "resolved")}
                  >
                    Marquer résolu
                  </button>
                </div>
              </article>
            ))
          )}
        </div>
      )}

      {tab === "audit" && (
        <div className="card table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Action</th>
                <th>Cible</th>
                <th>IP tronquée</th>
              </tr>
            </thead>
            <tbody>
              {auditLogs.map((log) => (
                <tr key={log.id}>
                  <td>{new Date(log.created_at).toLocaleString("fr-FR")}</td>
                  <td>
                    <code>{log.action}</code>
                  </td>
                  <td>
                    {log.target_type} {log.target_id ? `(${log.target_id.slice(0, 8)}…)` : ""}
                  </td>
                  <td>{log.ip_truncated ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

