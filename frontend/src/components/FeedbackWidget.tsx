import { FormEvent, useState } from "react";
import { useLocation } from "react-router-dom";
import { apiFetch } from "@/lib/api";

export function FeedbackWidget() {
  const location = useLocation();
  const [open, setOpen] = useState(false);
  const [category, setCategory] = useState<"bug" | "idea">("bug");
  const [message, setMessage] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [sending, setSending] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setSending(true);
    setError(null);
    setStatusMsg(null);
    try {
      await apiFetch("/users/feedback", {
        method: "POST",
        body: JSON.stringify({
          category,
          message,
          page_url: location.pathname,
        }),
      });
      setMessage("");
      setStatusMsg("Merci ! Votre retour a bien été transmis à l'équipe ARIS.");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Connectez-vous pour envoyer un retour d'expérience.",
      );
    } finally {
      setSending(false);
    }
  }

  return (
    <div style={{ marginTop: "0.75rem" }}>
      <button
        type="button"
        className="btn btn-secondary"
        onClick={() => {
          setOpen((o) => !o);
          setStatusMsg(null);
          setError(null);
        }}
      >
        {open ? "Fermer le retour d'expérience" : "Signaler un problème ou proposer une idée"}
      </button>

      {open && (
        <form
          onSubmit={handleSubmit}
          className="card"
          style={{ marginTop: "0.75rem", maxWidth: "520px" }}
        >
          <h2 style={{ fontSize: "1rem" }}>Votre retour sur le portail</h2>
          {error && (
            <div role="alert" className="alert alert-error">
              {error}
            </div>
          )}
          {statusMsg && (
            <div role="status" className="alert alert-success">
              {statusMsg}
            </div>
          )}
          <div className="form-field">
            <label htmlFor="fb-cat">Type de retour</label>
            <select
              id="fb-cat"
              value={category}
              onChange={(e) => setCategory(e.target.value as "bug" | "idea")}
            >
              <option value="bug">Signaler un problème</option>
              <option value="idea">Proposer une idée</option>
            </select>
          </div>
          <div className="form-field">
            <label htmlFor="fb-msg">Message</label>
            <input
              id="fb-msg"
              type="text"
              required
              minLength={5}
              placeholder="Décrivez brièvement le problème ou votre suggestion…"
              value={message}
              onChange={(e) => setMessage(e.target.value)}
            />
          </div>
          <button type="submit" className="btn" disabled={sending}>
            {sending ? "Envoi…" : "Envoyer"}
          </button>
        </form>
      )}
    </div>
  );
}

