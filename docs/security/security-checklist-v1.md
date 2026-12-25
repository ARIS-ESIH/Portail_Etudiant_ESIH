# Liste de contrôle de sécurité — V1 (Annexe C)

Chaque ligne doit être vérifiée et cochée **avant le lancement du pilote V1**, avec la date et le nom du
vérificateur (documentation de référence, annexe C).

Deux niveaux de vérification :

- **Code et tests** : vérifié dans le dépôt, avec un test automatique qui tourne à chaque PR dans la CI.
  Fait le 2026-12-25 lors de la revue de sortie V1 ; à contre-signer par un membre de l'équipe.
- **Serveur** : ne peut être vérifié qu'une fois le portail installé sur le serveur de production
  (procédure dans [exploitation.md](../exploitation.md#6-vérifications-avant-le-pilote)). À cocher par la
  personne qui fait la vérification, avec la date.

| # | Contrôle sécurité V1 | Code et tests (2026-12-25) | Serveur | Date | Vérifié par |
| :-: | :--- | :--- | :-: | :--- | :--- |
| 1 | HTTPS partout, certificats valides, en-têtes de sécurité (HSTS, CSP, X-Content-Type-Options, X-Frame-Options) | ✅ En-têtes dans `infra/caddy/Caddyfile` ; build de production testé avec ces en-têtes : aucune ressource bloquée (police Montserrat servie localement). API et frontend accessibles uniquement via Caddy. L'API refuse de démarrer en production sans HTTPS (`tests/test_config_safety.py`) | [ ] | | |
| 2 | Mots de passe hachés avec Argon2id, longueur minimale (10 car.) et liste de mots de passe courants appliquées | ✅ `app/core/security.py` ; `tests/test_auth.py` | — | | |
| 3 | Cookies `HttpOnly`, `Secure`, `SameSite` ; protection CSRF active | ✅ Cookies HttpOnly + SameSite, jeton CSRF sur toutes les requêtes d'écriture ; `Secure` imposé en production (l'API refuse de démarrer sinon) | [ ] | | |
| 4 | Limitation de débit (rate limiting) sur connexion, réinitialisation de mot de passe et assistant | ✅ Connexion, mot de passe oublié, inscription et assistant limités ; l'adresse IP n'est plus falsifiable par l'en-tête X-Forwarded-For (`tests/test_rbac_and_audit.py`, `tests/test_assistant.py`) | — | | |
| 5 | Tests automatiques d'autorisation (RBAC) passés pour chaque rôle | ✅ Matrice complète testée pour les 5 rôles (`tests/test_rbac_matrix.py`) | — | | |
| 6 | Validation stricte des entrées (Pydantic) et requêtes paramétrées | ✅ Schémas Pydantic sur toutes les routes, requêtes SQLAlchemy paramétrées (aucune requête SQL construite à la main) | — | | |
| 7 | Téléversements : types/tailles vérifiés, renommage, analyse antivirus, stockage hors racine web, téléchargement forcé | ✅ Extension **et contenu** vérifiés, taille max, renommage UUID, stockage hors racine web, téléchargement forcé, analyse ClamAV obligatoire (refus si l'antivirus est indisponible) (`tests/test_uploads_antivirus.py`) | [ ] | | |
| 8 | Aucune dépendance avec faille connue critique (`pip-audit` & `npm audit` verts) | ✅ pip-audit : aucune faille ; npm audit : 0 faille après mise à jour de react-router-dom et Vite. Les deux audits sont **bloquants** dans la CI | [ ] CI verte sur `main` | | |
| 9 | Aucun secret dans le dépôt Git, secrets renouvelés en cas de doute | ✅ Aucun secret dans l'historique ; `.env`, `backups/` et `secrets/` ignorés ; l'API refuse de démarrer en production avec la clé ou le mot de passe par défaut | — | | |
| 10 | Sauvegarde chiffrée configurée et test de restauration récent validé | ✅ `infra/backup/` testé sur PostgreSQL : chiffrement AES-256, restauration dans une base temporaire réussie, échec détecté si la phrase secrète est fausse ou le fichier altéré | [ ] ligne « OK » récente dans `backups/restore-tests.log` | | |
| 11 | Journal d'audit actif sur toutes les actions sensibles et consultable par l'administrateur | ✅ Connexions, inscriptions, rôles, annonces, ressources, clubs, imports, création d'administrateur, fichiers refusés par l'antivirus ; onglet « Journal d'audit » de la page Admin | — | | |
| 12 | Double authentification (2FA TOTP) active et obligatoire pour tous les administrateurs | ✅ Connexion refusée sans 2FA pour un administrateur ; premier administrateur créé avec sa 2FA par `app.cli.create_admin` (`tests/test_create_admin.py`) | [ ] premier admin créé sur le serveur | | |

Une ligne est terminée quand ses deux colonnes sont cochées (ou « — » quand aucune vérification sur le
serveur n'est nécessaire), avec la date et le nom.
