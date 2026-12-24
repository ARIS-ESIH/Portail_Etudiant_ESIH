# Feuille de route V2 / V3 et organisation de l'équipe

Ce document prépare le travail à trois personnes sur les versions V2 et V3. Le périmètre de chaque version
reprend la documentation de référence ([ARIS_Portail_Etudiant_Documentation.pdf](../ARIS_Portail_Etudiant_Documentation.pdf),
sections 6.4 et 6.5). Les pistes sont attribuées (tableau de la section 4) ; le détail des tâches de la V2
par personne et par sprint est dans [plan-v2.md](plan-v2.md).

## 1. Point de départ : état de la V1

| Domaine | État V1 | Où regarder |
| :--- | :--- | :--- |
| Authentification, rôles, audit | Livré (argon2id, 2FA admin, CSRF, journal d'audit) | `backend/app/modules/auth`, `audit` |
| Emploi du temps intensif | Livré : matières par blocs de 30 h / 60 h, intra et finaux calculés | `backend/app/modules/timetable`, [D-003](decisions/D-003-emploi-du-temps-intensif.md) |
| Annonces, calendrier, ressources, clubs, notifications | Livré | `backend/app/modules/*`, `frontend/src/pages` |
| Assistant **M. Latouche** | V1 à règles, ancré sur les données autorisées de l'utilisateur ; aucun modèle d'IA | `backend/app/modules/assistant`, [D-004](decisions/D-004-assistant-m-latouche.md) |
| Interface premium ESIH | Livré (mobile-first, mode sombre, états vides/erreur/hors ligne) | `frontend/src/styles` |

### Reste à faire hérité de la V1

- Congés, jours fériés et pauses entre blocs (aujourd'hui, tout jour ouvré d'un bloc est un jour de cours).
- Journée des finaux : heure et salle propres à chaque matière (aujourd'hui une salle facultative par matière).
- Écran d'administration des matières (création/modification unitaires ; l'API existe déjà, l'interface utilise l'import CSV).
- Validations ESIH en attente : logo officiel, couleurs exactes, photo du campus, textes officiels (voir [D-001](decisions/D-001-open-decisions-v0-v1.md)).
- **Image d'accueil à remplacer** : `frontend/public/images/hero-provisoire-ia.jpg` est une image générée par IA (signature C2PA). Elle ne doit pas être présentée comme une photo de l'ESIH ; la remplacer par une photographie authentique autorisée avant toute mise en production.

## 2. V2 — Assistant IA (3 mai → 30 juin 2027)

Objectif : M. Latouche répond aux questions sur les **documents publics** de l'ESIH, en citant ses sources.

- Conversation avec réponse progressive, citations, aveu d'ignorance, pouce haut/bas, historique supprimable.
- Administration du corpus : ajout, retrait, réindexation, statistiques.
- Dossier `ai/` : ingestion, découpage, vectorisation (pgvector), recherche, génération, évaluation.
- Jeu de 200 questions ; cibles : exactitude ≥ 70 %, fidélité aux sources ≥ 90 %.
- Sécurité : service d'IA cloisonné, filtrage des injections d'instructions, plafonds d'usage, journaux anonymisés.
- Le mode à règles de la V1 reste la solution de repli pour les questions personnelles (emploi du temps, notifications).

## 3. V3 — Services et mobilité (1er juillet → 30 septembre 2027)

- Application installable (PWA), consultation hors ligne de l'emploi du temps et des annonces.
- Notifications poussées.
- Interface en français et en créole (fichiers de traduction).
- Assistant affiné, avec accès à l'emploi du temps et aux annonces **sur autorisation de l'étudiant**.
- Notes en lecture seule, uniquement avec accord écrit de l'ESIH et revue de sécurité renforcée.
- 2FA proposée à tous.

## 4. Pistes de travail

Trois pistes, une par personne. Chaque piste a un **responsable** et un **binôme de relecture**, pour qu'au
moins deux personnes connaissent chaque module (facteur bus).

| Piste | Périmètre principal | Dossiers | Responsable | Binôme de relecture |
| :--- | :--- | :--- | :--- | :--- |
| **A — IA** | Corpus, RAG, choix du modèle, évaluation, affinage (V3) | `ai/`, `backend/app/modules/assistant` | Sass-1 (et coordination) | Stéphane |
| **B — Backend & données** | API, base de données, migrations, sécurité, notifications poussées, module notes | `backend/`, `infra/` | Stéphane | Matino |
| **C — Frontend & expérience** | Interface de conversation, PWA et hors ligne, créole, accessibilité | `frontend/` | Matino | Sass-1 |

Points de contact entre les pistes, à décider tôt :

- **A ↔ B** : contrat de l'API interne du service d'IA (format des réponses, citations, streaming).
- **A ↔ C** : format des messages et des sources affichés dans le panneau de M. Latouche.
- **B ↔ C** : schémas des réponses de l'API ; tout changement passe par une PR relue par les deux pistes.

## 5. Premières actions de l'équipe

1. ~~Se répartir les pistes~~ (fait, voir [plan-v2.md](plan-v2.md)) ; compléter `.github/CODEOWNERS` avec les identifiants GitHub de Stéphane et Matino.
2. Activer la protection des branches sur GitHub (voir [contributing.md](contributing.md#4-protection-des-branches-github)).
3. Créer la branche `develop` sur GitHub et y faire partir toutes les branches de travail.
4. Ouvrir une fiche (issue) par tâche de la V2 à partir des modèles du dépôt.
5. Décider des points encore ouverts de [D-001](decisions/D-001-open-decisions-v0-v1.md) : matériel IA, modèle et embeddings, conservation des conversations.
