import { FormEvent, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { apiFetch, UserProfile, roleLabel } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface TotpSetup {
  secret: string;
  provisioning_uri: string;
}

export function ProfilePage() {
  const navigate = useNavigate();
  const { refreshUser } = useAuth();
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [displayName, setDisplayName] = useState("");
  const [inApp, setInApp] = useState(true);
  const [emailAnnouncements, setEmailAnnouncements] = useState(true);
  const [weeklyDigest, setWeeklyDigest] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [totpSetup, setTotpSetup] = useState<TotpSetup | null>(null);
  const [totpCode, setTotpCode] = useState("");

  useEffect(() => {
    apiFetch<UserProfile>("/users/me")
      .then((data) => {
        setProfile(data);
        setDisplayName(data.display_name);
        setInApp(data.notification_preferences?.in_app ?? true);
        setEmailAnnouncements(data.notification_preferences?.email_announcements ?? true);
        setWeeklyDigest(data.notification_preferences?.weekly_digest ?? false);
      })
      .catch(() => setProfile(null))
      .finally(() => setLoading(false));
  }, []);

  async function handleSave(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    setMessage(null);
    try {
      const updated = await apiFetch<UserProfile>("/users/me", {
        method: "PATCH",
        body: JSON.stringify({
          display_name: displayName,
          notification_preferences: {
            in_app: inApp,
            email_announcements: emailAnnouncements,
            weekly_digest: weeklyDigest,
          },
        }),
      });
      setProfile(updated);
      await refreshUser();
      setMessage("Profil mis à jour.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible de mettre à jour le profil.");
    } finally {
      setSaving(false);
    }
  }

  async function handleSetup2FA() {
    setError(null);
    setMessage(null);
    try {
      const res = await apiFetch<TotpSetup>("/auth/2fa/setup", { method: "POST" });
      setTotpSetup(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur 2FA.");
    }
  }

  async function handleEnable2FA(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setMessage(null);
    try {
      const res = await apiFetch<{ message: string }>("/auth/2fa/enable", {
        method: "POST",
        body: JSON.stringify({ code: totpCode }),
      });
      setMessage(res.message);
      setTotpSetup(null);
      setTotpCode("");
      const updated = await apiFetch<UserProfile>("/users/me");
      setProfile(updated);
      await refreshUser();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Code TOTP invalide.");
    }
  }

  async function handleLogout() {
    try {
      await apiFetch("/auth/logout", { method: "POST" });
    } finally {
      // Retour à l'accueil public (hero avec la photo), même si la session avait déjà expiré
      await refreshUser();
      navigate("/", { replace: true });
      window.scrollTo(0, 0);
    }
  }

  if (loading) {
    return <p className="muted">Chargement du profil…</p>;
  }

  if (!profile) {
    return (
      <section className="form-card">
        <h1>Accès requis</h1>
        <p className="muted">Vous devez être connecté pour consulter et modifier votre profil.</p>
        <Link to="/connexion" className="btn">
          Aller à la connexion
        </Link>
      </section>
    );
  }

  return (
    <div className="stack" style={{ maxWidth: "560px", margin: "0 auto" }}>
      <section className="card" aria-labelledby="titre-profil">
        <h1 id="titre-profil" style={{ marginTop: 0 }}>
          Mon profil
        </h1>
        <p className="muted">{profile.email}</p>
        <p>
          {profile.roles.map((role) => (
            <span key={role} className="badge badge-navy">
              {roleLabel(role)}
            </span>
          ))}
          <span className={`badge${profile.totp_enabled ? " badge-accent" : ""}`}>
            {profile.totp_enabled ? "2FA activée" : "2FA désactivée"}
          </span>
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

        <form onSubmit={handleSave}>
          <div className="form-field">
            <label htmlFor="displayName">Nom affiché</label>
            <input
              id="displayName"
              type="text"
              required
              minLength={2}
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
            />
          </div>

          <fieldset style={{ border: "none", padding: 0, margin: "1rem 0" }}>
            <legend style={{ fontWeight: 600, marginBottom: "0.5rem" }}>
              Préférences de notification
            </legend>
            <label className="checkbox-row">
              <input type="checkbox" checked={inApp} onChange={(e) => setInApp(e.target.checked)} />
              Notifications dans le portail
            </label>
            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={emailAnnouncements}
                onChange={(e) => setEmailAnnouncements(e.target.checked)}
              />
              Courriels pour les annonces ciblées de ma promotion
            </label>
            <label className="checkbox-row">
              <input
                type="checkbox"
                checked={weeklyDigest}
                onChange={(e) => setWeeklyDigest(e.target.checked)}
              />
              Résumé hebdomadaire facultatif
            </label>
          </fieldset>

          <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
            <button type="submit" className="btn" disabled={saving}>
              {saving ? "Enregistrement…" : "Enregistrer"}
            </button>
            <button type="button" className="btn btn-secondary" onClick={handleLogout}>
              Se déconnecter
            </button>
          </div>
        </form>
      </section>

      <section className="card" aria-labelledby="titre-2fa">
        <h2 id="titre-2fa">Sécurité — Double authentification (2FA)</h2>
        <p className="muted" style={{ fontSize: "0.9rem" }}>
          Protégez votre compte avec une application de codes temporaires (FreeOTP, Google
          Authenticator, Aegis). Obligatoire pour les administrateurs.
        </p>

        {!profile.totp_enabled && !totpSetup && (
          <button type="button" className="btn btn-secondary" onClick={handleSetup2FA}>
            Configurer la double authentification
          </button>
        )}

        {totpSetup && (
          <form onSubmit={handleEnable2FA} style={{ marginTop: "0.75rem" }}>
            <div className="alert alert-warn">
              Ajoutez cette clé secrète dans votre application d&apos;authentification :<br />
              <strong style={{ wordBreak: "break-all" }}>{totpSetup.secret}</strong>
            </div>
            <div className="form-field">
              <label htmlFor="enable-totp">Code à 6 chiffres généré</label>
              <input
                id="enable-totp"
                type="text"
                inputMode="numeric"
                required
                minLength={6}
                maxLength={8}
                placeholder="123456"
                value={totpCode}
                onChange={(e) => setTotpCode(e.target.value)}
              />
            </div>
            <button type="submit" className="btn">
              Activer la 2FA
            </button>
          </form>
        )}
      </section>
    </div>
  );
}
