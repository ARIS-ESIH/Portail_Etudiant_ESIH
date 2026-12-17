import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";

export function LoginPage() {
  const navigate = useNavigate();
  const { refreshUser } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [totpCode, setTotpCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await apiFetch("/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email,
          password,
          totp_code: totpCode.trim() || null,
        }),
      });
      await refreshUser();
      navigate("/emploi-du-temps");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Échec de la connexion.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="form-card" aria-labelledby="titre-connexion">
      <h1 id="titre-connexion">Connexion</h1>
      <p className="muted">Connectez-vous avec votre adresse institutionnelle ESIH.</p>

      {error && (
        <div role="alert" className="alert alert-error">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit}>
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
          <label htmlFor="password">Mot de passe</label>
          <input
            id="password"
            type="password"
            required
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </div>

        <div className="form-field">
          <label htmlFor="totp">Code 2FA (obligatoire pour les administrateurs)</label>
          <input
            id="totp"
            type="text"
            inputMode="numeric"
            autoComplete="one-time-code"
            placeholder="000000 (si activé)"
            value={totpCode}
            onChange={(e) => setTotpCode(e.target.value)}
          />
        </div>

        <button type="submit" className="btn" disabled={loading}>
          {loading ? "Connexion en cours…" : "Se connecter"}
        </button>
      </form>

      <p className="muted" style={{ marginTop: "1.25rem", fontSize: "0.9rem" }}>
        <Link to="/mot-de-passe-oublie">Mot de passe oublié ?</Link> ·{" "}
        <Link to="/inscription">Créer un compte</Link>
      </p>
    </section>
  );
}
