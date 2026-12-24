import { FormEvent, useState } from "react";
import { openPortalAssistant } from "@/components/AssistantWidget";
import { LatoucheAvatar } from "@/components/LatoucheAvatar";

/** Barre d'entrée « Demander à M. Latouche » : ouvre le panneau de l'assistant avec la question. */
export function AssistantPromptBar({ placeholder, compact = false }: { placeholder: string; compact?: boolean }) {
  const [question, setQuestion] = useState("");

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    openPortalAssistant(question.trim());
    setQuestion("");
  }

  return (
    <form
      className={`assistant-entry-bar${compact ? " assistant-entry-compact" : ""}`}
      onSubmit={handleSubmit}
      role="search"
      aria-label="Demander à M. Latouche, l'assistant du portail"
    >
      <span className="assistant-entry-icon" aria-hidden="true">
        <LatoucheAvatar size={compact ? 28 : 32} />
      </span>
      <input
        type="text"
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        placeholder={placeholder}
        aria-label="Poser une question à M. Latouche"
      />
      <button type="submit" className="btn btn-navy">
        Demander
      </button>
    </form>
  );
}
