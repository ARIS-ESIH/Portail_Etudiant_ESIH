# Liste de contrôle de sécurité — V1 (Annexe C)

Chaque ligne doit être vérifiée et cochée **avant le lancement du pilote V1**, avec la date et le nom du vérificateur.

| # | Contrôle sécurité V1 | Statut | Date | Vérifié par |
| :-: | :--- | :-: | :--- | :--- |
| 1 | HTTPS partout, certificats valides, en-têtes de sécurité (HSTS, CSP, X-Content-Type-Options, X-Frame-Options) | [ ] | | |
| 2 | Mots de passe hachés avec Argon2id, longueur minimale (10 car.) et liste de mots de passe courants appliquées | [ ] | | |
| 3 | Cookies `HttpOnly`, `Secure`, `SameSite` ; protection CSRF active | [ ] | | |
| 4 | Limitation de débit (rate limiting) sur connexion et réinitialisation de mot de passe | [ ] | | |
| 5 | Tests automatiques d'autorisation (RBAC) passés pour chaque rôle | [ ] | | |
| 6 | Validation stricte des entrées (Pydantic) et requêtes paramétrées | [ ] | | |
| 7 | Téléversements : types/tailles vérifiés, renommage, analyse antivirus, stockage hors racine web, téléchargement forcé | [ ] | | |
| 8 | Aucune dépendance avec faille connue critique (`pip-audit` & `npm audit` verts) | [ ] | | |
| 9 | Aucun secret dans le dépôt Git, secrets renouvelés en cas de doute | [ ] | | |
| 10 | Sauvegarde chiffrée configurée et test de restauration récent validé | [ ] | | |
| 11 | Journal d'audit actif sur toutes les actions sensibles et consultable par l'administrateur | [ ] | | |
| 12 | Double authentification (2FA TOTP) active et obligatoire pour tous les administrateurs | [ ] | | |

