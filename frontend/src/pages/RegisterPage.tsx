import { FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import { apiFetch } from "@/lib/api";

interface RegisterResult {
  message: string;
}

export function RegisterPage() {
  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSuccess(null);
    setLoading(true);
    try {
      const data = await apiFetch<RegisterResult>("/auth/register", {
        method: "POST",
        body: JSON.stringify({
          display_name: displayName,
          email,
          password,
        }),
      });
      setSuccess(data.message);
      setPassword("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Échec de l'inscription.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="form-card" aria-labelledby="titre-inscription">
      <h1 id="titre-inscription">Créer un compte</h1>
      <p className="muted">
        Réservé aux membres de l&apos;ESIH. Un lien de vérification à usage unique vous sera envoyé.
      </p>

      {error && (
        <div role="alert" className="alert alert-error">
          {error}
        </div>
      )}
      {success && (
        <div role="status" className="alert alert-success">
          {success}
        </div>
      )}

      <form onSubmit={handleSubmit}>
        <div className="form-field">
          <label htmlFor="displayName">Nom affiché</label>
          <input
            id="displayName"
            type="text"
            required
            minLength={2}
            autoComplete="name"
            placeholder="Ex. Marie Pierre"
            value={displayName}
            onChange={(e) => setDisplayName(e.target.value)}
          />
        </div>

        <div className="form-field">
          <label htmlFor="email">Adresse institutionnelle</label>
          <input
            id="email"
            type="email"
            required
            autoComplete="email"
            placeholder="prenom.nom@esih.edu"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>

        <div className="form-field">
          <label htmlFor="password">Mot de passe (10 caractères minimum)</label>
          <input
            id="password"
            type="password"
            required
            minLength={10}
            autoComplete="new-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </div>

        <button type="submit" className="btn" disabled={loading}>
          {loading ? "Création en cours…" : "Créer mon compte"}
        </button>
      </form>

      <p className="muted" style={{ marginTop: "1.25rem", fontSize: "0.9rem" }}>
        Déjà inscrit ? <Link to="/connexion">Se connecter</Link>
      </p>
    </section>
  );
}

