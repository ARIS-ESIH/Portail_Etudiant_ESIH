# Spécifications de la Version 1 (V1) — Portail de base

> **Idée directrice :** « Tout au même endroit » — ouvrir une seule adresse et voir ce qui compte aujourd'hui : mes cours, mes annonces, mes échéances.
> **Vision :** Qu'un étudiant de l'ESIH trouve en moins de **30 secondes** l'information dont il a besoin, depuis son téléphone, même avec une connexion faible.
> **Date limite V1 :** 31 mars 2027 (gel des fonctionnalités : 15 mars 2027, pilote de 50 étudiants en avril 2027).

## 1. Fonctionnalités V1 (F1 à F12) et ordre de développement

### Priorité 1 — Socle (à développer en premier)
| Réf. | Fonctionnalité | Description | Priorité | Module Backend |
| :--- | :--- | :--- | :--- | :--- |
| **F1** | Authentification | Inscription par adresse institutionnelle vérifiée par lien unique, connexion, déconnexion, mot de passe oublié, sessions sécurisées (Argon2id, cookies HttpOnly/Secure/SameSite, 2FA obligatoire pour admins) | Indispensable | `auth` |
| **F2** | Profil | Nom, promotion, filière, langue préférée, photo facultative, préférences de notification | Indispensable | `users` |
| **F10** | Administration | Gestion des comptes et des rôles, modération, tableau de bord d'usage, journal d'audit | Indispensable | `admin`, `audit` |

### Priorité 2 — Cœur métier indispensable
| Réf. | Fonctionnalité | Description | Priorité | Module Backend |
| :--- | :--- | :--- | :--- | :--- |
| **F3** | Annonces officielles | Publication par personnel/délégués/clubs, catégories, ciblage par promotion, annonces épinglées, date de fin, pièces jointes | Indispensable | `announcements` |
| **F4** | Calendrier et événements | Examens, échéances, événements école/clubs ; vue liste et vue mois ; export iCal | Indispensable | `events` |
| **F5** | Emplois du temps | Consultation par promotion et par jour ; import par fichier CSV par l'administration ; signalement des changements | Indispensable | `timetable` |
| **F11** | Interface responsive | Mobile d'abord, français, contraste et lisibilité conformes à l'accessibilité, mode sombre facultatif | Indispensable | `frontend` |

### Priorité 3 — Fonctionnalités importantes & souhaitables
| Réf. | Fonctionnalité | Description | Priorité | Module Backend |
| :--- | :--- | :--- | :--- | :--- |
| **F6** | Ressources pédagogiques | Bibliothèque classée par cours et promotion : supports, sujets, liens ; téléversement par rôles autorisés avec validation | Importante | `resources` |
| **F7** | Clubs et activités | Annuaire des clubs, page de présentation, événements, demande d'adhésion | Importante | `clubs` |
| **F8** | Notifications | Notifications dans le portail et courriel pour les annonces ciblées ; résumé hebdomadaire facultatif | Importante | `notifications` |
| **F12** | Retour d'expérience | Bouton « Signaler un problème ou proposer une idée » relié au suivi du projet | Importante | `admin` / `feedback` |
| **F9** | Recherche | Recherche simple dans les annonces, événements, ressources et clubs | Souhaitable | transverse |

## 2. Ce que la V1 NE contient PAS (discipline de périmètre)

Pour protéger la date limite du 31 mars 2027, les éléments suivants sont **strictement exclus de la V1** :
- Pas d'assistant IA (prévu en **V2** — corpus et prototype préparés en parallèle).
- Pas de notes ni de relevés (prévu en **V3**, sous réserve d'accord écrit de l'ESIH).
- Pas d'application installable hors ligne / PWA (prévu en **V3**).
- Pas de messagerie privée entre étudiants (BlindChat en réserve).
- Pas de paiements, scolarité financière ni inscriptions académiques.

## 3. Exigences non fonctionnelles V1

- **Performance :** Page d'accueil chargée en **< 3 secondes** en 3G simulée ; poids de page réduit ; mise en cache des listes.
- **Disponibilité :** Objectif **99 %** en période scolaire ; page d'état simple en cas de panne.
- **Compatibilité :** Navigateurs récents Android, iOS et ordinateur ; téléphones d'entrée de gamme.
- **Sécurité :** Aucune donnée sensible en clair ; HTTPS partout ; liste de contrôle Annexe C validée à 100 %.
- **Maintenabilité :** Code documenté, tests unitaires/intégration/E2E sur parcours critiques, déploiement reproductible.
- **Accessibilité :** Navigation au clavier, contrastes suffisants, textes alternatifs, tailles ajustables.

## 4. Critères d'acceptation de sortie V1

1. Un étudiant peut créer son compte, confirmer son adresse et se connecter sans aide.
2. Les annonces ciblées n'apparaissent que pour les promotions concernées.
3. L'emploi du temps d'au moins une promotion est importé (CSV) et affiché correctement.
4. Un administrateur peut créer, modifier, archiver un contenu et consulter le journal d'audit.
5. Les 12 points V1 de la liste de contrôle de sécurité (Annexe C) sont tous passés.
6. Le pilote de 50 étudiants est réalisé, avec une enquête de satisfaction (cible ≥ 4/5) et une liste priorisée de corrections.


### Suivi des critères de sortie (revue du 2026-12-25)

| # | État | Preuve |
| :-: | :--- | :--- |
| 1 | ✅ Vérifié en local de bout en bout (inscription, confirmation, connexion). Sur le serveur : à confirmer avec un vrai envoi de courriel | Parcours testé dans le navigateur ; [exploitation.md](exploitation.md#6-vérifications-avant-le-pilote) |
| 2 | ✅ | `test_announcements_promotion_targeting_and_delegate_rbac`, `test_rbac_matrix` ; scénario navigateur (une annonce L2 invisible pour un étudiant de L1A) |
| 3 | ✅ | `test_timetable_csv_import_and_student_view` ; affichage vérifié à l'écran |
| 4 | ✅ Premier administrateur créé par `app.cli.create_admin` ; annonces créées, modifiées, archivées et rétablies depuis l'interface ; journal d'audit consultable | `test_create_admin` ; scénario navigateur avec 2FA |
| 5 | ✅ côté code et tests ; les cases « serveur » restent à cocher après installation | [Annexe C](security/security-checklist-v1.md) |
| 6 | ⏳ À réaliser avec les étudiants | [Kit du pilote](pilote-v1/protocole.md) |
