# Modèle de données & Matrice RBAC (V1)

## 1. Modèle de données V1 (PostgreSQL)

Basé sur la section 3.3 du document de référence. Toutes les migrations sont gérées via **Alembic** (versionnées et rejouables).

| Entité | Champs principaux | Relations clés |
| :--- | :--- | :--- |
| **Utilisateur (`users`)** | `id` (UUID), `email` (adresse institutionnelle unique), `password_hash` (Argon2id), `status` (`pending_verification`, `active`, `disabled`), `totp_secret` (chiffré, 2FA), `totp_enabled`, `created_at`, `last_login_at` | 1-1 `profiles`, N-N `roles` |
| **Profil (`profiles`)** | `user_id`, `display_name`, `promotion_id`, `program_id` (filière), `preferred_language` (`fr` par défaut), `avatar_path`, `notification_preferences` (JSONB) | N-1 `promotions`, N-1 `programs` |
| **Rôle (`roles` / `user_roles`)** | `id`, `name` (`student`, `delegate`, `club_manager`, `teacher`, `admin`) — un utilisateur peut cumuler plusieurs rôles | N-N `users` |
| **Promotion & Filière (`promotions`, `programs`)** | `id`, `label`, `academic_year`, `program_id`, rattachements | 1-N `profiles`, N-N `announcements` |
| **Annonce (`announcements`)** | `id`, `title`, `content`, `category`, `author_id`, `target_scope` (global / promotions / club / cours), `is_pinned`, `published_at`, `expires_at`, `status`, `attachments` | N-1 `users`, N-N `promotions` |
| **Événement (`events`)** | `id`, `title`, `description`, `location`, `starts_at`, `ends_at`, `organizer_type` (`school` / `club`), `organizer_id`, `created_by` | N-1 `clubs` (optionnel) |
| **Emploi du temps intensif (`course_modules`)** | `id`, `promotion_id`, `course_code`, `course_title`, `teacher_name`, `start_date` (lundi), `total_hours` (30/60), `slot` (morning/midday), `intra_mode` (exam/homework), `final_room`, `change_note`, `updated_at` — séances calculées, voir D-003 | N-1 `promotions` (qui porte la salle attitrée `room`) |
| **Ressource (`resources`)** | `id`, `title`, `resource_type` (`slides`, `exam`, `link`, `other`), `file_path` ou `external_url`, `course_id`, `promotion_id`, `uploader_id`, `validation_status` (`pending`, `approved`, `rejected`), `validated_by` | N-1 `courses`, N-1 `promotions`, N-1 `users` |
| **Club & Adhésion (`clubs`, `club_memberships`)** | `id`, `name`, `slug`, `description`, `status` ; adhésion : `club_id`, `user_id`, `role` (`manager`, `member`), `membership_status` (`pending`, `approved`, `rejected`) | N-N `users` |
| **Notification (`notifications`)** | `id`, `recipient_id`, `type`, `title`, `body`, `link`, `is_read`, `channel` (`in_app`, `email`), `created_at` | N-1 `users` |
| **Journal d'audit (`audit_logs`)** | `id`, `actor_id`, `action`, `target_type`, `target_id`, `metadata` (JSONB sans PII inutile), `ip_truncated`, `created_at` | N-1 `users` |
| **Retour d'expérience (`feedbacks`)** | `id`, `user_id` (optionnel), `message`, `page_url`, `status` (`new`, `triaged`, `resolved`), `created_at` | N-1 `users` |

## 2. Matrice d'autorisations (RBAC — Section 4.2)

> **Règle impérative :** Le contrôle d'accès est vérifié **côté serveur à chaque requête** (par rôle et par objet), jamais uniquement dans l'interface. Chaque rôle fait l'objet de tests automatiques d'autorisation.

| Action | Étudiant (`student`) | Délégué (`delegate`) | Resp. Club (`club_manager`) | Enseignant (`teacher`) | Admin (`admin`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Lire les annonces de sa promotion | Oui | Oui | Oui | Oui | Oui |
| Publier une annonce | Non | Sa promotion | Son club | Ses cours | Oui (tout) |
| Déposer une ressource | Après validation | Après validation | Non | Oui (direct) | Oui (direct) |
| Valider une ressource | Non | Non | Non | Ses cours | Oui (tout) |
| Gérer une page de club | Non | Non | Son club | Non | Oui (tout) |
| Importer un emploi du temps (CSV) | Non | Non | Non | Non | Oui |
| Gérer comptes et rôles | Non | Non | Non | Non | Oui |
| Consulter le journal d'audit | Non | Non | Non | Non | Oui |

## 3. Cartographie de l'API (`/api/v1`)

| Préfixe | Module | Responsabilité |
| :--- | :--- | :--- |
| `/api/v1/health` | `main` | Santé de l'API et de la base de données |
| `/api/v1/auth` | `auth` | Inscription, vérification email, login, refresh (rotation), logout, reset password, 2FA TOTP |
| `/api/v1/users` | `users` | Profil courant (`/me`), préférences, promotions & filières |
| `/api/v1/announcements` | `announcements` | CRUD annonces ciblées, épinglage, pièces jointes |
| `/api/v1/events` | `events` | CRUD événements, vues liste/mois, export iCal (`.ics`) |
| `/api/v1/timetable` | `timetable` | Consultation par promotion/jour/semaine, import CSV admin, signalement de changements |
| `/api/v1/resources` | `resources` | Dépôt, file de validation, téléchargement forcé sécurisé |
| `/api/v1/clubs` | `clubs` | Annuaire, gestion page club, demandes d'adhésion |
| `/api/v1/notifications` | `notifications` | Centre de notifications in-app, marquage lu, préférences courriel |
| `/api/v1/admin` | `admin` | Gestion comptes/rôles, modération 1-clic, statistiques agrégées, retours d'expérience |
| `/api/v1/audit` | `audit` | Consultation filtrée du journal d'audit (admin uniquement) |

