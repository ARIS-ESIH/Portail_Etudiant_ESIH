# Plan de la V2 : répartition des tâches

**Période :** 3 mai → 30 juin 2027 · **Équipe :** Sass-1, Stéphane, Matino
**Objectif de la V2 :** M. Latouche répond aux questions sur les documents publics de l'ESIH, en citant ses
sources (voir [roadmap-v2-v3.md](roadmap-v2-v3.md#2-v2--assistant-ia-3-mai--30-juin-2027)).

## 1. Qui fait quoi

| Personne | Piste | Rôle | Relit le travail de |
| :--- | :--- | :--- | :--- |
| **Sass-1** | A — IA | Responsable de la piste IA et coordination du projet | Matino (piste C) |
| **Stéphane** | B — Backend & données | Responsable de la piste backend | Sass-1 (piste A) |
| **Matino** | C — Frontend & expérience | Responsable de la piste frontend | Stéphane (piste B) |

Chaque relecteur est la personne avec qui la piste a le plus d'échanges : Stéphane relit l'IA (contrat de
l'API interne), Matino relit le backend (schémas des réponses), Sass-1 relit le frontend (affichage des
réponses de M. Latouche). Ainsi, au moins deux personnes connaissent chaque module.

La répartition peut être échangée d'un commun accord : il suffit de modifier ce tableau, celui de la feuille de
route et `.github/CODEOWNERS`.

## 2. Calendrier des sprints

| Sprint | Dates | Ce qui doit être prêt à la fin |
| :--- | :--- | :--- |
| S1 | 3 → 14 mai | Contrats d'API figés, corpus inventorié, PostgreSQL + pgvector en place, maquette du panneau |
| S2 | 17 → 28 mai | Première réponse de bout en bout (question → recherche → réponse avec sources), même imparfaite |
| S3 | 31 mai → 11 juin | Streaming, avis pouce haut/bas, historique, admin du corpus, plafonds d'usage |
| S4 | 14 → 25 juin | Évaluation sur 200 questions atteinte, revue de sécurité, tests de bout en bout |
| Stabilisation | 28 → 30 juin | Corrections uniquement, recette sur staging, étiquette `v2.0.0` |

**Point de synchronisation obligatoire, fin S1 :** les trois contrats ci-dessous sont écrits et validés par les
trois personnes. Personne ne doit attendre l'autre ensuite : le frontend travaille sur une fausse API, l'IA
sur un script local.

| Contrat | Entre | Contenu | Rédigé par |
| :--- | :--- | :--- | :--- |
| API interne du service d'IA | A ↔ B | Requête (question, contexte autorisé), réponse (texte, sources, confiance), erreurs, délais | Sass-1 |
| API publique de conversation | B ↔ C | `POST /assistant/chat` en streaming (SSE), historique, avis, admin du corpus | Stéphane |
| Format d'affichage | A ↔ C | Comment une source est citée, cas « je ne sais pas », messages d'erreur | Matino |

Le résultat est consigné dans une fiche de décision `docs/decisions/D-005-contrats-api-assistant.md`.

## 3. Tâches par personne

Chaque ligne correspond à une fiche (issue) GitHub, créée avec le modèle « Tâche ». L'identifiant (A1, B2…)
est repris dans le titre de la fiche et dans le nom de la branche, par exemple `feature/ai-a2-ingestion`.

### Sass-1 — Piste A : IA

| ID | Tâche | Sprint | Critère de réussite |
| :--- | :--- | :--- | :--- |
| A1 | Inventaire du corpus : règlement, calendrier académique, programmes, procédures, avec l'accord de l'ESIH pour chaque document | S1 | Liste validée, documents rangés avec leur source et leur date |
| A2 | Ingestion et découpage des documents (`ai/ingest`) avec métadonnées (titre, section, lien, date) | S1–S2 | Un document ajouté est découpé et retrouvable |
| A3 | Choix du modèle et des embeddings : comparer 3 modèles ouverts sur 30 questions | S1–S2 | Fiche de décision mise à jour dans D-001, choix justifié par des chiffres |
| A4 | Recherche dans le corpus (pgvector + mots-clés) | S2 | Pour 30 questions test, le bon passage est dans les 5 premiers résultats au moins 8 fois sur 10 |
| A5 | Génération : réponse en français, citations, aveu d'ignorance, ton de M. Latouche | S2–S3 | Aucune réponse sans source ; « je ne sais pas » quand rien n'est trouvé |
| A6 | Routage : questions personnelles → mode à règles V1 ; questions sur les documents → IA | S3 | Les tests V1 de l'assistant passent toujours |
| A7 | Protection contre l'injection d'instructions dans les questions et les documents | S3 | Jeu de 20 tentatives d'injection, toutes neutralisées |
| A8 | Jeu de 200 questions et script d'évaluation ; version courte (20 questions) dans la CI | S3–S4 | Exactitude ≥ 70 %, fidélité aux sources ≥ 90 % |

**Coordination (Sass-1) :** animer les points de sprint, obtenir les validations de l'ESIH (nom de M. Latouche,
logo, photo d'accueil, droits sur les documents du corpus), préparer la recette et la version `v2.0.0`.

### Stéphane — Piste B : Backend & données

| ID | Tâche | Sprint | Critère de réussite |
| :--- | :--- | :--- | :--- |
| B1 | PostgreSQL + pgvector en local (Docker) et sur staging ; la CI teste les migrations sur PostgreSQL | S1 | `alembic upgrade head` passe sur une base PostgreSQL vide |
| B2 | Tables : documents du corpus, conversations, messages, sources citées, avis | S1–S2 | Migration réversible, schéma décrit dans `data-model-and-rbac.md` |
| B3 | Service d'IA cloisonné : conteneur séparé, appelé uniquement par le backend, avec délai maximal | S2 | Le service d'IA n'a accès ni à la base des utilisateurs ni à Internet |
| B4 | API de conversation : `POST /assistant/chat` en streaming, historique, suppression de l'historique, avis | S2–S3 | Tests d'intégration et de droits (un étudiant ne voit que ses conversations) |
| B5 | API d'administration du corpus : ajout, retrait, réindexation, statistiques | S3 | Réservée aux administrateurs, chaque action inscrite au journal d'audit |
| B6 | Plafonds d'usage par utilisateur, limites de tentatives sur connexion et inscription, journaux anonymisés | S3 | Au-delà du plafond, réponse 429 avec un message clair |
| B7 | Hérité de la V1 : congés et jours fériés (table gérée par l'admin, décalage des blocs et des examens) | S1–S2 | Un jour férié décale le bloc, l'intra et le final ; tests à jour |
| B8 | Hérité de la V1 : journée des finaux avec heure et salle par matière | S4 | Chaque étudiant voit sa salle d'examen le jour des finaux |
| B9 | Revue de sécurité de la V2 (avec Sass-1) | S4 | Checklist de `docs/security` remplie, problèmes bloquants corrigés |

### Matino — Piste C : Frontend & expérience

| ID | Tâche | Sprint | Critère de réussite |
| :--- | :--- | :--- | :--- |
| C1 | Maquette du panneau de conversation V2 sur une fausse API (réponse progressive, sources, « je ne sais pas ») | S1 | Démontrable en revue de sprint sans backend |
| C2 | Panneau branché sur la vraie API : streaming, cartes de sources cliquables, pouce haut/bas | S2–S3 | Fonctionne sur mobile et ordinateur, en mode clair et sombre |
| C3 | Historique des conversations et bouton « Effacer mon historique » | S3 | Après suppression, plus rien ne s'affiche, même après rechargement |
| C4 | Écran d'administration du corpus : liste, ajout, retrait, état de l'indexation, statistiques | S3 | Utilisable par un administrateur sans aide |
| C5 | Hérité de la V1 : écran d'administration des matières (création et modification unitaires ; l'API existe) et des jours fériés (avec B7) | S2–S4 | Plus besoin du CSV pour corriger une matière |
| C6 | Accessibilité du panneau : lecteur d'écran pendant le streaming, clavier, contrastes | S4 | Parcours complet au clavier, annonces correctes au lecteur d'écran |
| C7 | Tests de bout en bout dans la CI (connexion, emploi du temps, M. Latouche, déconnexion) | S4 | Les tests tournent à chaque PR |
| C8 | Remplacer l'image d'accueil générée par IA dès que la photo autorisée est reçue | Dès réception | Plus aucune image générée par IA sur le portail |

## 4. Dépendances à surveiller

- **C2 dépend de B4**, et B4 dépend de B3 et A5 : si B4 prend du retard, C2 continue sur la fausse API de C1.
- **A2 et A4 dépendent de B1** (pgvector) : en attendant, Sass-1 peut travailler sur une base locale.
- **C5 dépend de B7** pour les jours fériés ; la partie « matières » peut commencer dès S2.
- **A1 dépend de l'ESIH** : demander les documents et les autorisations dès maintenant, c'est le risque n° 1 du calendrier.

## 5. Décisions à prendre avant le 3 mai

À trancher ensemble (voir [D-001](decisions/D-001-open-decisions-v0-v1.md)) :

1. Matériel pour l'IA : poste avec carte graphique ou calcul externe ponctuel (échéance 31 mars 2027).
2. Modèle et embeddings : cadre de la comparaison A3 (échéance 30 avril 2027).
3. Durée de conservation des conversations et contenu des journaux.
4. Confirmation du nom **M. Latouche** par le comité ARIS.
