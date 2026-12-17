import { useEffect, useState } from "react";
import { Link, NavLink, Outlet } from "react-router-dom";
import { FeedbackWidget } from "@/components/FeedbackWidget";
import { useAuth } from "@/lib/auth";

export function Layout() {
  const { user, hasRole } = useAuth();
  const [theme, setTheme] = useState<"light" | "dark">(() => {
    const saved = localStorage.getItem("aris-theme");
    return saved === "dark" ? "dark" : "light";
  });

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("aris-theme", theme);
  }, [theme]);

  function toggleTheme() {
    setTheme((prev) => (prev === "light" ? "dark" : "light"));
  }

  return (
    <>
      <a href="#contenu-principal" className="skip-link">
        Aller au contenu principal
      </a>

      <div className="utility-bar">
        <div className="container utility-inner">
          <span>École Supérieure d&apos;Infotronique d&apos;Haïti · Club ARIS (Software &amp; AI)</span>
          <a href="https://www.esih.edu/" target="_blank" rel="noreferrer">
            Site officiel esih.edu ↗
          </a>
        </div>
      </div>

      <header className="site-header">
        <div className="container header-inner">
          <Link to="/" className="brand">
            <span className="brand-mark" aria-hidden="true">
              ESIH
            </span>
            <span>
              <span className="brand-title">Portail Étudiant</span>
              <span className="brand-sub">Infotronique · Vie universitaire</span>
            </span>
          </Link>

          <nav aria-label="Navigation principale" className="nav-links">
            <NavLink to="/emploi-du-temps">Emploi du temps</NavLink>
            <NavLink to="/annonces">Annonces</NavLink>
            <NavLink to="/calendrier">Calendrier</NavLink>
            <NavLink to="/ressources">Ressources</NavLink>
            <NavLink to="/clubs">Clubs</NavLink>
            <NavLink to="/recherche">Recherche</NavLink>
            <NavLink to="/notifications">Alertes</NavLink>
            {hasRole("admin") && <NavLink to="/admin">Administration</NavLink>}
            {user ? (
              <NavLink to="/profil">{user.display_name.split(" ")[0]}</NavLink>
            ) : (
              <NavLink to="/connexion">Connexion</NavLink>
            )}
            <button
              type="button"
              className="theme-toggle"
              onClick={toggleTheme}
              aria-label={theme === "light" ? "Activer le mode sombre" : "Activer le mode clair"}
              title={theme === "light" ? "Passer en mode sombre" : "Passer en mode clair"}
            >
              {theme === "light" ? "☾ Sombre" : "☀ Clair"}
            </button>
          </nav>
        </div>
      </header>

      <main id="contenu-principal" className="container main-content">
        <Outlet />
      </main>

      <footer className="site-footer">
        <div className="container footer-inner">
          <p>
            <strong>Portail Étudiant ESIH</strong> — Projet de l&apos;équipe{" "}
            <strong>Software &amp; AI</strong> du club ARIS.
          </p>
          <p className="muted">
            <a href="https://www.esih.edu/" target="_blank" rel="noreferrer">
              esih.edu
            </a>{" "}
            · <Link to="/confidentialite">Politique de confidentialité</Link> ·{" "}
            <Link to="/connexion">Connexion</Link> · <Link to="/inscription">Inscription</Link>
          </p>
          <FeedbackWidget />
        </div>
      </footer>
    </>
  );
}
