import { useEffect, useLayoutEffect, useRef } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AssistantPromptBar } from "@/components/AssistantPromptBar";
import "@/styles/home-immersive.css";

/*
 * Accueil public immersif (voir docs/brief-ui-premium-assistant-ia.md, section « Hero immersif »).
 * Deux variantes à comparer, mêmes photo, textes et destinations :
 *   - A (par défaut, « sobre ») : hero sans assistant, barre M. Latouche juste après ;
 *   - B (« intégrative »)       : barre assistant compacte sous les actions du hero.
 * Choix par l'URL : /?hero=a ou /?hero=b
 */

const MAIN_SERVICES = [
  {
    to: "/emploi-du-temps",
    tag: "Aujourd'hui",
    title: "Emploi du temps",
    description: "Votre prochaine séance, la salle, le bloc en cours, les dates d'intra et de final.",
    cta: "Voir mes cours",
    tone: "navy",
  },
  {
    to: "/annonces",
    tag: "Officiel",
    title: "Annonces",
    description: "Les communiqués de l'ESIH et de votre classe, au même endroit.",
    cta: "Lire les annonces",
    tone: "crimson",
  },
  {
    to: "/calendrier",
    tag: "À venir",
    title: "Échéances",
    description: "Intras, journées de finaux et événements du campus, exportables dans votre agenda.",
    cta: "Voir le calendrier",
    tone: "light",
  },
];

const LIFE_SERVICES = [
  {
    to: "/ressources",
    title: "Ressources",
    description: "Supports de cours et anciens sujets validés par les enseignants.",
  },
  {
    to: "/clubs",
    title: "Clubs",
    description: "ARIS, CIPHER (cybersécurité) et la vie associative du campus.",
  },
  {
    to: "/recherche",
    title: "Recherche",
    description: "Un cours, une annonce ou une ressource en quelques lettres.",
  },
];

const ACCESS_STEPS = [
  { title: "Créez votre compte", text: "Avec votre adresse ESIH (@esih.edu)." },
  { title: "Confirmez votre e-mail", text: "Un lien de vérification vous est envoyé." },
  { title: "Choisissez votre classe", text: "L1A, L1B, L2, L3 ou L4 : votre emploi du temps s'affiche." },
];

/** Révèle les éléments [data-reveal] une seule fois à leur entrée dans l'écran. */
function useRevealOnScroll(rootRef: React.RefObject<HTMLElement | null>) {
  useEffect(() => {
    const root = rootRef.current;
    if (!root) return;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced || !("IntersectionObserver" in window)) return; // contenu déjà visible par défaut
    const items = Array.from(root.querySelectorAll<HTMLElement>("[data-reveal]"));
    // Ne masquer que ce qui est encore sous la ligne de flottaison
    const pending = items.filter((el) => el.getBoundingClientRect().top > window.innerHeight * 0.92);
    pending.forEach((el) => el.classList.add("reveal-pending"));
    const io = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (!entry.isIntersecting) continue;
          entry.target.classList.add("reveal-in");
          entry.target.classList.remove("reveal-pending");
          io.unobserve(entry.target);
        }
      },
      { rootMargin: "0px 0px -8% 0px", threshold: 0.12 },
    );
    pending.forEach((el) => io.observe(el));
    return () => io.disconnect();
  }, [rootRef]);
}

/** Mesure l'en-tête réel pour que le hero remplisse exactement le premier écran. */
function useHeroOffset(heroRef: React.RefObject<HTMLElement | null>) {
  useLayoutEffect(() => {
    const hero = heroRef.current;
    if (!hero) return;
    const update = () => {
      const top = hero.getBoundingClientRect().top + window.scrollY;
      hero.style.setProperty("--hero-offset", `${Math.round(top)}px`);
    };
    update();
    window.addEventListener("resize", update);
    return () => window.removeEventListener("resize", update);
  }, [heroRef]);
}

/** Masque le bouton flottant de M. Latouche tant que le hero est à l'écran (il a sa propre entrée). */
function useHideFabDuringHero(heroRef: React.RefObject<HTMLElement | null>) {
  useEffect(() => {
    const hero = heroRef.current;
    if (!hero || !("IntersectionObserver" in window)) return;
    const io = new IntersectionObserver(([entry]) => {
      document.body.classList.toggle("hero-in-view", entry.intersectionRatio > 0.35);
    }, { threshold: [0, 0.35, 1] });
    io.observe(hero);
    return () => {
      io.disconnect();
      document.body.classList.remove("hero-in-view");
    };
  }, [heroRef]);
}

export function PublicHome() {
  const [params] = useSearchParams();
  const variant = params.get("hero") === "b" ? "b" : "a";
  const rootRef = useRef<HTMLDivElement>(null);
  const heroRef = useRef<HTMLElement>(null);
  const nextRef = useRef<HTMLElement>(null);

  useRevealOnScroll(rootRef);
  useHeroOffset(heroRef);
  useHideFabDuringHero(heroRef);

  function scrollToNext() {
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    nextRef.current?.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "start" });
    nextRef.current?.focus({ preventScroll: true });
  }

  return (
    <div className="public-home public-home-immersive" ref={rootRef} data-hero-variant={variant}>
      <section className="hero-immersive" ref={heroRef} aria-labelledby="hero-title">
        <picture className="hero-immersive-media">
          <source
            type="image/webp"
            srcSet="/images/hero-provisoire-ia-640.webp 640w, /images/hero-provisoire-ia-960.webp 960w, /images/hero-provisoire-ia-1344.webp 1344w"
            sizes="100vw"
          />
          <img
            src="/images/hero-provisoire-ia.jpg"
            alt="Illustration provisoire : étudiants travaillant ensemble"
            width={1344}
            height={756}
            fetchPriority="high"
            decoding="async"
          />
        </picture>
        <div className="hero-immersive-veil" aria-hidden="true" />

        <div className="container hero-immersive-inner">
          <div className="hero-immersive-content">
            <span className="hero-eyebrow">École Supérieure d&apos;Infotronique d&apos;Haïti</span>
            <h1 id="hero-title">
              Votre vie académique,
              <br />
              au même endroit.
            </h1>
            <p className="hero-lead">
              Cours, annonces, examens et ressources de l&apos;ESIH, réunis dans votre espace étudiant.
            </p>
            <div className="hero-immersive-actions">
              <Link to="/connexion" className="btn btn-hero-primary">
                Se connecter
              </Link>
              <button type="button" className="btn btn-hero-ghost" onClick={scrollToNext}>
                Découvrir les services
              </button>
            </div>
            {variant === "b" && (
              <div className="hero-assistant">
                <AssistantPromptBar compact placeholder="Ex. Quand a lieu mon prochain intra ?" />
              </div>
            )}
            <p className="hero-register">
              Pas encore de compte ? <Link to="/inscription">Créer un compte étudiant</Link>
            </p>
          </div>
        </div>

        <button type="button" className="hero-scroll-hint" onClick={scrollToNext} aria-label="Défiler vers les services du portail">
          <span>Défiler pour découvrir</span>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden="true">
            <path d="M6 9l6 6 6-6" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </button>
      </section>

      <div className="public-sections">
        {variant === "a" && (
          <section className="home-section home-assistant-section" ref={nextRef} tabIndex={-1} aria-labelledby="assistant-heading" data-reveal>
            <div className="home-assistant-intro">
              <h2 id="assistant-heading">Demander à M. Latouche</h2>
              <p className="muted">L&apos;assistant du portail : posez votre question en langage naturel.</p>
            </div>
            <AssistantPromptBar placeholder="Ex. Quand a lieu mon prochain intra ?" />
          </section>
        )}

        <section
          className="home-section"
          ref={variant === "b" ? nextRef : undefined}
          tabIndex={variant === "b" ? -1 : undefined}
          aria-labelledby="services-heading"
        >
          <div className="home-section-head" data-reveal>
            <h2 id="services-heading">L&apos;essentiel de votre semaine</h2>
            <p className="muted">Ce que vous consultez le plus, en un geste.</p>
          </div>
          <div className="main-services">
            {MAIN_SERVICES.map((s, i) => (
              <Link
                key={s.to}
                to={s.to}
                className={`main-service main-service-${s.tone}`}
                data-reveal
                style={{ "--reveal-i": i } as React.CSSProperties}
              >
                <span className="main-service-tag">{s.tag}</span>
                <h3>{s.title}</h3>
                <p>{s.description}</p>
                <span className="main-service-cta">{s.cta} →</span>
              </Link>
            ))}
          </div>
        </section>

        <section className="home-section" aria-labelledby="life-heading">
          <div className="home-section-head" data-reveal>
            <h2 id="life-heading">Vie étudiante</h2>
            <p className="muted">Ressources, clubs et recherche pour aller plus loin.</p>
          </div>
          <div className="life-services">
            {LIFE_SERVICES.map((s, i) => (
              <Link
                key={s.to}
                to={s.to}
                className="life-service"
                data-reveal
                style={{ "--reveal-i": i } as React.CSSProperties}
              >
                <h3>{s.title}</h3>
                <p className="muted">{s.description}</p>
              </Link>
            ))}
          </div>
        </section>

        <section className="home-section home-access" aria-labelledby="access-heading" data-reveal>
          <div className="home-access-text">
            <h2 id="access-heading">Accéder au portail</h2>
            <p className="muted">
              Le portail est réservé aux étudiants et au personnel de l&apos;ESIH. Les annonces et votre emploi
              du temps s&apos;affichent après connexion.
            </p>
            <div className="home-access-actions">
              <Link to="/inscription" className="btn btn-navy">
                Créer un compte étudiant
              </Link>
              <Link to="/connexion" className="btn btn-secondary">
                Se connecter
              </Link>
            </div>
            <a className="home-access-official" href="https://www.esih.edu/" target="_blank" rel="noreferrer">
              Site officiel de l&apos;ESIH ↗
            </a>
          </div>
          <ol className="home-access-steps">
            {ACCESS_STEPS.map((step, i) => (
              <li key={step.title}>
                <span className="step-num" aria-hidden="true">
                  {i + 1}
                </span>
                <div>
                  <strong>{step.title}</strong>
                  <span className="muted">{step.text}</span>
                </div>
              </li>
            ))}
          </ol>
        </section>
      </div>
    </div>
  );
}
