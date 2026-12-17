export function PrivacyPage() {
  return (
    <article className="card">
      <h1>Politique de confidentialité</h1>
      <p className="muted">
        Conformément au principe de minimisation et de transparence du Portail Étudiant ESIH (ARIS
        Software &amp; AI), cette page explique quelles données sont collectées, pourquoi et combien
        de temps.
      </p>

      <h2 style={{ marginTop: "1.5rem" }}>1. Données collectées</h2>
      <ul>
        <li>
          <strong>Adresse courriel institutionnelle :</strong> utilisée pour vérifier votre
          appartenance à l&apos;ESIH, sécuriser la connexion et envoyer les notifications choisies.
        </li>
        <li>
          <strong>Nom affiché, promotion et filière :</strong> utilisés pour afficher vos cours et
          les annonces qui concernent votre promotion.
        </li>
        <li>
          <strong>Journal de sécurité :</strong> les actions sensibles enregistrent une adresse IP
          tronquée (anonymisée) afin de prévenir les abus.
        </li>
      </ul>

      <h2 style={{ marginTop: "1.25rem" }}>2. Sécurité et conservation</h2>
      <ul>
        <li>Vos mots de passe ne sont jamais stockés en clair (hachage Argon2id).</li>
        <li>Toutes les communications sont chiffrées en HTTPS.</li>
        <li>Aucun traceur publicitaire n&apos;est utilisé ; les statistiques d&apos;usage sont agrégées.</li>
        <li>
          Les comptes inactifs sont supprimés ou anonymisés selon la durée fixée avec
          l&apos;administration de l&apos;ESIH.
        </li>
      </ul>

      <h2 style={{ marginTop: "1.25rem" }}>3. Vos droits</h2>
      <p>
        Vous pouvez à tout moment consulter votre profil, corriger vos informations ou demander la
        désactivation et la suppression de votre compte. Pour signaler un incident de sécurité,
        contactez l&apos;équipe ARIS (engagement de réponse sous 72 heures).
      </p>
    </article>
  );
}

