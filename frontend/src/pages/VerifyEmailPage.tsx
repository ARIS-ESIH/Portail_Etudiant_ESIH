import { FormEvent, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { apiFetch } from "@/lib/api";

export function VerifyEmailPage() {
  const [params] = useSearchParams();
  const [token, setToken] = useState(params.get("token") ?? "");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function verify(rawToken: string) {
    setLoading(true);
    setError(null);
    setStatusMsg(null);
    try {
      const res = await apiFetch<{ message: string }>("/auth/verify-email", {
        method: "POST",
        body: JSON.stringify({ token: rawToken.trim() }),
      });
      setStatusMsg(res.message);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Lien invalide ou expiré.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    const initial = params.get("token");
    if (initial) {
      void verify(initial);
    }
  }, [params]);

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (token.trim()) void verify(token);
  }

  return (
    <section className="form-card" aria-labelledby="titre-verify">
      <h1 id="titre-verify">Vérification d&apos;adresse institutionnelle</h1>
      <p className="muted">
        Confirmez votre adresse <code>@esih.edu</code> avec le jeton reçu par courriel.
      </p>

      {error && (
        <div role="alert" className="alert alert-error">
          {error}
        </div>
      )}
      {statusMsg && (
        <div role="status" className="alert alert-success">
          {statusMsg}{" "}
          <Link to="/connexion" style={{ fontWeight: 700, marginLeft: "0.35rem" }}>
            Se connecter →
          </Link>
        </div>
      )}

      <form onSubmit={handleSubmit}>
        <div className="form-field">
          <label htmlFor="verify-token">Jeton de vérification</label>
          <input
            id="verify-token"
            type="text"
            required
            minLength={16}
            value={token}
            onChange={(e) => setToken(e.target.value)}
          />
        </div>
        <button type="submit" className="btn" disabled={loading}>
          {loading ? "Vérification…" : "Activer mon compte"}
        </button>
      </form>
    </section>
  );
}

