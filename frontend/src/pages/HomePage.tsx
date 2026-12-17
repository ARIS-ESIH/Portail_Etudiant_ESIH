import { Link } from "react-router-dom";
import { useAuth } from "@/lib/auth";

const V1_SECTIONS = [
  {
    to: "/emploi-du-temps",
    tag: "Cours",
    title: "Emploi du temps",
    description:
      "Consultez vos séances par promotion et par jour, avec signalement immédiat des changements de salle ou d'horaire.",
  },
  {
    to: "/annonces",
    tag: "Officiel",
    title: "Annonces officielles",
    description:
      "Recevez uniquement les informations fiables qui concernent votre promotion, publiées par l'ESIH et vos délégués.",
  },
  {
    to: "/calendrier",
    tag: "Échéances",
    title: "Calendrier et événements",
    description:
      "Examens, dates limites académiques et événements des clubs — vue liste, vue mois et export iCal (.ics).",
  },
  {
    to: "/ressources",
    tag: "Bibliothèque",
    title: "Ressources pédagogiques",
    description:
      "Supports de cours, anciens sujets d'examen et liens vérifiés par les enseignants de l'ESIH.",
  },
  {
    to: "/clubs",
    tag: "Campus",
    title: "Clubs et activités",
    description:
      "Découvrez la vie associative (ARIS, Cybersécurité…) et envoyez votre demande d'adhésion en un clic.",
  },
  {
    to: "/recherche",
    tag: "Rapide",
    title: "Recherche globale",
    description:
      "Trouvez en moins de 30 secondes une annonce, un examen, un support de cours ou un club.",
  },
];

export function HomePage() {
  const { user } = useAuth();

  return (
    <>
      <section className="esih-hero" aria-labelledby="hero-title">
        <h1 id="hero-title">
          {user
            ? `Bonjour ${user.display_name}, tout votre campus ESIH au même endroit`
            : "Tout au même endroit pour votre vie étudiante à l'ESIH"}
        </h1>
        <p>
          Un point d&apos;entrée unique, léger et fiable pour consulter vos cours, vos annonces
          officielles et vos échéances depuis votre téléphone, même sur une connexion limitée.
        </p>
        <div className="esih-hero-actions">
          {user ? (
            <>
              <Link to="/emploi-du-temps" className="btn">
                Voir mon emploi du temps
              </Link>
              <Link to="/annonces" className="btn btn-light">
                Lire les annonces
              </Link>
            </>
          ) : (
            <>
              <Link to="/connexion" className="btn">
                Se connecter (@esih.edu)
              </Link>
              <Link to="/inscription" className="btn btn-light">
                Créer un compte étudiant
              </Link>
            </>
          )}
        </div>
      </section>

      <section aria-label="Services du portail V1">
        <div className="grid grid-3">
          {V1_SECTIONS.map((item) => (
            <Link key={item.to} to={item.to} className="card-link">
              <article className="card">
                <span className="badge badge-navy" style={{ marginBottom: "0.45rem" }}>
                  {item.tag}
                </span>
                <h2>{item.title}</h2>
                <p className="muted" style={{ margin: 0, fontSize: "0.92rem" }}>
                  {item.description}
                </p>
              </article>
            </Link>
          ))}
        </div>
      </section>
    </>
  );
}
