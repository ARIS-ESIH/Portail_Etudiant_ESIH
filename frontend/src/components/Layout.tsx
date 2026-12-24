import { useEffect, useRef, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { AssistantWidget } from "@/components/AssistantWidget";
import { EsihBrandMark } from "@/components/EsihBrandMark";
import { FeedbackWidget } from "@/components/FeedbackWidget";
import { OfflineBanner } from "@/components/UiStates";
import { apiFetch, NotificationList } from "@/lib/api";
import { useAuth } from "@/lib/auth";

export function Layout() {
  const { user, hasRole } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const [theme, setTheme] = useState<"light" | "dark">(() => {
    const saved = localStorage.getItem("aris-theme");
    return saved === "dark" ? "dark" : "light";
  });
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const closeDrawerBtnRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("aris-theme", theme);
  }, [theme]);

  useEffect(() => {
    setDrawerOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!user) {
      setUnreadCount(0);
      return;
    }
    apiFetch<NotificationList>("/notifications")
      .then((res) => setUnreadCount(res.unread_count))
      .catch(() => {
        // Ne pas bloquer la navigation si les alertes ne répondent pas
      });
  }, [user, location.pathname]);

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape" && drawerOpen) {
        setDrawerOpen(false);
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        navigate("/recherche");
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [drawerOpen, navigate]);

  useEffect(() => {
    if (drawerOpen) {
      document.body.style.overflow = "hidden";
      setTimeout(() => closeDrawerBtnRef.current?.focus(), 40);
    } else {
      document.body.style.overflow = "";
    }
    return () => {
      document.body.style.overflow = "";
    };
  }, [drawerOpen]);

  function toggleTheme() {
    setTheme((prev) => (prev === "light" ? "dark" : "light"));
  }

  return (
    <>
      <a href="#contenu-principal" className="skip-link">
        Aller au contenu principal
      </a>

      <OfflineBanner />

      <div className="utility-bar">
        <div className="container utility-inner">
          <span>École Supérieure d&apos;Infotronique d&apos;Haïti · Espace académique</span>
          <a href="https://www.esih.edu/" target="_blank" rel="noreferrer">
            Site officiel esih.edu ↗
          </a>
        </div>
      </div>

      <header className="site-header">
        <div className="container header-inner">
          <Link to="/" className="brand" aria-label="ESIH — Portail Étudiant, accueil">
            <EsihBrandMark size={40} />
            <span className="brand-text">
              <span className="brand-eyebrow">ESIH</span>
              <span className="brand-title">Portail Étudiant</span>
            </span>
          </Link>

          <nav aria-label="Navigation principale" className="desktop-nav">
            <NavLink to="/emploi-du-temps">Emploi du temps</NavLink>
            <NavLink to="/annonces">Annonces</NavLink>
            <NavLink to="/calendrier">Calendrier</NavLink>
            <NavLink to="/ressources">Ressources</NavLink>
            <NavLink to="/clubs">Clubs</NavLink>
            {hasRole("admin") && <NavLink to="/admin">Admin</NavLink>}
          </nav>

          <div className="system-actions" aria-label="Actions système">
            <Link
              to="/recherche"
              className="sys-icon-btn"
              aria-label="Recherche globale (Ctrl+K)"
              title="Recherche globale (Ctrl+K)"
            >
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden="true">
                <circle cx="11" cy="11" r="7" />
                <path d="M20 20l-3.5-3.5" strokeLinecap="round" />
              </svg>
              <span className="sys-label-desktop">Recherche</span>
            </Link>

            <Link
              to="/notifications"
              className="sys-icon-btn"
              aria-label={
                unreadCount > 0 ? `Alertes (${unreadCount} non lues)` : "Alertes et notifications"
              }
              title="Alertes"
            >
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1" aria-hidden="true">
                <path d="M18 8a6 6 0 10-12 0c0 7-3 9-3 9h18s-3-2-3-9" strokeLinecap="round" strokeLinejoin="round" />
                <path d="M13.73 21a2 2 0 01-3.46 0" strokeLinecap="round" />
              </svg>
              {unreadCount > 0 && (
                <span className="sys-badge" aria-hidden="true">
                  {unreadCount > 9 ? "9+" : unreadCount}
                </span>
              )}
            </Link>

            <button
              type="button"
              className="sys-icon-btn desktop-only-btn"
              onClick={toggleTheme}
              aria-label={theme === "light" ? "Activer le mode sombre" : "Activer le mode clair"}
              title={theme === "light" ? "Mode sombre" : "Mode clair"}
            >
              <span aria-hidden="true">{theme === "light" ? "☾" : "☀"}</span>
            </button>

            {user ? (
              <NavLink to="/profil" className="account-pill desktop-only-btn">
                <span className="account-avatar" aria-hidden="true">
                  {user.display_name.slice(0, 1).toUpperCase()}
                </span>
                <span>{user.display_name.split(" ")[0]}</span>
              </NavLink>
            ) : (
              <NavLink to="/connexion" className="account-pill account-pill-cta desktop-only-btn">
                Connexion
              </NavLink>
            )}

            <button
              type="button"
              className="sys-icon-btn mobile-menu-btn"
              onClick={() => setDrawerOpen(true)}
              aria-expanded={drawerOpen}
              aria-controls="mobile-drawer"
              aria-label="Ouvrir le menu de navigation"
            >
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden="true">
                <path d="M4 7h16M4 12h16M4 17h16" strokeLinecap="round" />
              </svg>
            </button>
          </div>
        </div>
      </header>

      {drawerOpen && (
        <div
          className="drawer-backdrop"
          role="presentation"
          onClick={(e) => {
            if (e.target === e.currentTarget) setDrawerOpen(false);
          }}
        >
          <aside
            id="mobile-drawer"
            className="mobile-drawer"
            role="dialog"
            aria-modal="true"
            aria-label="Menu principal ESIH"
          >
            <div className="drawer-header">
              <div className="brand">
                <EsihBrandMark size={34} />
                <span className="brand-text">
                  <span className="brand-eyebrow">ESIH</span>
                  <span className="brand-title">Portail Étudiant</span>
                </span>
              </div>
              <button
                ref={closeDrawerBtnRef}
                type="button"
                className="icon-btn-light"
                onClick={() => setDrawerOpen(false)}
                aria-label="Fermer le menu"
              >
                ✕
              </button>
            </div>

            <nav className="drawer-nav" aria-label="Menu mobile">
              <NavLink to="/">Accueil</NavLink>
              <NavLink to="/emploi-du-temps">Emploi du temps</NavLink>
              <NavLink to="/annonces">Annonces</NavLink>
              <NavLink to="/calendrier">Calendrier</NavLink>
              <NavLink to="/ressources">Ressources</NavLink>
              <NavLink to="/clubs">Clubs</NavLink>
              <NavLink to="/notifications">
                Notifications {unreadCount > 0 ? `(${unreadCount})` : ""}
              </NavLink>
              {hasRole("admin") && <NavLink to="/admin">Administration</NavLink>}
              <hr className="drawer-sep" />
              {user ? (
                <NavLink to="/profil">Mon profil ({user.display_name})</NavLink>
              ) : (
                <>
                  <NavLink to="/connexion">Se connecter</NavLink>
                  <NavLink to="/inscription">Créer un compte</NavLink>
                </>
              )}
              <button type="button" className="drawer-action" onClick={toggleTheme}>
                {theme === "light" ? "☾ Passer en mode sombre" : "☀ Passer en mode clair"}
              </button>
              <a
                href="https://www.esih.edu/"
                target="_blank"
                rel="noreferrer"
                className="drawer-ext-link"
              >
                Site officiel esih.edu ↗
              </a>
            </nav>
          </aside>
        </div>
      )}

      <main id="contenu-principal" className="container main-content">
        <Outlet />
      </main>

      <AssistantWidget />

      <footer className="site-footer">
        <div className="container footer-grid">
          <div>
            <div className="footer-brand">
              <EsihBrandMark size={34} />
              <div>
                <strong>ESIH — Portail Étudiant</strong>
                <p className="muted" style={{ margin: "0.15rem 0 0", fontSize: "0.82rem" }}>
                  École Supérieure d&apos;Infotronique d&apos;Haïti
                </p>
              </div>
            </div>
            <p className="muted" style={{ margin: "0.75rem 0 0", fontSize: "0.83rem" }}>
              Projet réalisé par l&apos;équipe <strong>Software &amp; AI</strong> du club ARIS.
            </p>
          </div>

          <div className="footer-links">
            <a href="https://www.esih.edu/" target="_blank" rel="noreferrer">
              Site officiel esih.edu ↗
            </a>
            <Link to="/confidentialite">Politique de confidentialité</Link>
            <Link to="/recherche">Recherche globale</Link>
            {user ? (
              <Link to="/profil">Mon compte</Link>
            ) : (
              <>
                <Link to="/connexion">Connexion</Link>
                <Link to="/inscription">Inscription</Link>
              </>
            )}
          </div>

          <div className="footer-feedback">
            <FeedbackWidget />
          </div>
        </div>
      </footer>
    </>
  );
}
