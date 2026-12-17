import { FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import { apiFetch } from "@/lib/api";

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    setMessage(null);
    try {
      const res = await apiFetch<{ message: string }>("/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      setMessage(res.message);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible d'envoyer la demande.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="form-card" aria-labelledby="titre-forgot">
      <h1 id="titre-forgot">Mot de passe oublié</h1>
      <p className="muted">
        Entrez votre adresse institutionnelle pour recevoir un lien de réinitialisation à usage
        unique.
      </p>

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

      <form onSubmit={handleSubmit}>
        <div className="form-field">
          <label htmlFor="forgot-email">Adresse institutionnelle</label>
          <input
            id="forgot-email"
            type="email"
            required
            placeholder="prenom.nom@esih.edu"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>
        <button type="submit" className="btn" disabled={loading}>
          {loading ? "Envoi…" : "Envoyer le lien"}
        </button>
      </form>

      <p className="muted" style={{ marginTop: "1rem", fontSize: "0.9rem" }}>
        Vous avez déjà un jeton ?{" "}
        <Link to="/reinitialiser-mot-de-passe">Réinitialiser mon mot de passe</Link>
      </p>
    </section>
  );
}

