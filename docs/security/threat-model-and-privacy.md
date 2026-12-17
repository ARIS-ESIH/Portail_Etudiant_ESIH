# Modèle de menaces, Sécurité & Données personnelles (V1)

Basé sur le **Chapitre 4** du document de référence. La sécurité est intégrée dès la conception (Security & Privacy by Design).

## 1. Exigences d'authentification (Section 4.1)

- **Inscription :** restreinte aux adresses institutionnelles (`ALLOWED_EMAIL_DOMAINS`), lien de vérification à durée limitée et à usage unique.
- **Mots de passe :** longueur minimale **10 caractères**, vérification contre les listes de mots de passe courants, hachage **Argon2id**.
- **Sessions :**
  - Jeton d'accès courte durée (**15 minutes**).
  - Jeton de renouvellement (**refresh token**) avec **rotation** à chaque usage.
  - Stockage exclusif en cookies `HttpOnly`, `Secure` (en staging/prod), `SameSite`.
  - Révocation immédiate à la déconnexion et au changement de mot de passe.
- **Anti brute-force :** limitation de débit par compte et par IP, délai croissant, alertes dans le journal d'audit.
- **Double authentification (2FA TOTP) :** obligatoire pour les `admin`, facultative pour les autres en V1.
- **Réinitialisation :** lien à usage unique, **réponse identique** que le compte existe ou non (anti-énumération).

## 2. Modèle de menaces et mesures V1 (Section 4.3)

| Menace | Mesure technique V1 |
| :--- | :--- |
| Injection SQL / XSS | ORM SQLAlchemy (requêtes paramétrées), validation Pydantic stricte, échappement React, politique CSP via Caddy |
| Vol de session / CSRF | Cookies `HttpOnly`/`Secure`/`SameSite`, jetons anti-CSRF sur requêtes mutantes, durée de vie courte (15 min) |
| Contrôle d'accès défaillant | Dépendances RBAC FastAPI côté serveur (rôle + propriété de l'objet), tests automatisés par rôle |
| Téléversement dangereux | Liste blanche d'extensions/MIME, taille max (`10 Mo`), renommage UUID, stockage hors racine web, analyse antivirus, en-tête `Content-Disposition: attachment` |
| Déni de service (DoS) | Rate limiting (connexion, reset, API), timeouts, mise en cache |
| Dépendances vulnérables | Audit automatique CI (`pip-audit` / `npm audit`) à chaque PR |
| Fuite de secrets | Variables d'environnement uniquement, `.env` ignoré par Git, scan de secrets en CI |
| Perte de données | Sauvegarde quotidienne chiffrée, copie hors site, test de restauration trimestriel |
| Abus de contenu | Modération, signalement, journal d'audit, retrait en 1 clic par un administrateur |

## 3. Inventaire des données personnelles (Minimisation — Section 4.4)

| Donnée | Finalité | Obligatoire | Conservation |
| :--- | :--- | :---: | :--- |
| Adresse email institutionnelle | Authentification, vérification, notifications | Oui | Durée du compte actif + délai ESIH |
| Nom affiché | Identification (auteur d'annonce, profil, club) | Oui | Durée du compte |
| Promotion et filière | Ciblage des annonces et emploi du temps | Oui | Durée du compte |
| Photo de profil | Personnalisation | Non | Supprimable à tout moment |
| Adresse IP (tronquée) | Journal d'audit sécurité | Automatique | Rotation selon politique ESIH |

- **Transparence :** une page `/confidentialite` en français explique quoi, pourquoi et combien de temps.
- **Droits :** consultation, rectification et demande de suppression de compte accessibles depuis le profil.
- **Statistiques d'usage :** strictement agrégées et anonymisées, **aucun traceur publicitaire**.

## 4. Procédure de gestion d'incident (Section 4.5)

1. **Détecter** (alertes journal sécurité, signalement sur l'adresse dédiée — engagement de réponse sous 72 h).
2. **Contenir** (révocation des sessions/secrets, désactivation de compte ou module).
3. **Corriger** (correctif testé, revue de sécurité, déploiement).
4. **Informer** (communication transparente aux personnes concernées et au comité ARIS / ESIH).

