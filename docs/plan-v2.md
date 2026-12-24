# Plan de la V2 : répartition des tâches

**Période :** 3 mai → 30 juin 2027 · **Équipe :** Sass-1, Stéphane, Matino
**Objectif de la V2 :** M. Latouche répond aux questions sur les documents publics de l'ESIH, en citant ses
sources (voir [roadmap-v2-v3.md](roadmap-v2-v3.md#2-v2--assistant-ia-3-mai--30-juin-2027)).

## 1. Principe : tout le monde fait un peu de tout

Le travail n'est pas découpé par couche (IA / backend / frontend) mais **par fonctionnalité**. Chacun prend
en charge quelques fonctionnalités de bout en bout : la partie IA, l'API et l'écran. Résultat :

- chacun touche à l'IA, au backend et au frontend pendant la V2 ;
- une fonctionnalité a un seul porteur, qui sait quand elle est terminée ;
- personne n'est indispensable : les trois connaissent l'ensemble du code.

| Personne | Fonctionnalités portées | En plus |
| :--- | :--- | :--- |
| **Sass-1** | Le corpus (documents de l'ESIH), son administration, les avis des étudiants, l'évaluation | Coordination du projet |
| **Stéphane** | La conversation : génération des réponses, service d'IA, API en streaming, historique | Base PostgreSQL + pgvector |
| **Matino** | La recherche et la confiance : choix du modèle, recherche, panneau de conversation, sécurité de l'IA | Jours fériés (hérité V1) |

**Relecture :** chaque PR est relue par l'une des deux autres personnes, en alternant, pour que chacun
voie passer le code de tout le monde. Une PR qui modifie un contrat d'API (section 3) est relue par les deux.

## 2. Calendrier des sprints

| Sprint | Dates | Ce qui doit être prêt à la fin |
| :--- | :--- | :--- |
| S1 | 3 → 14 mai | Contrats d'API figés, corpus inventorié, PostgreSQL + pgvector en place, maquette du panneau |
| S2 | 17 → 28 mai | Première réponse de bout en bout (question → recherche → réponse avec sources), même imparfaite |
| S3 | 31 mai → 11 juin | Streaming, avis pouce haut/bas, historique, admin du corpus, plafonds d'usage |
| S4 | 14 → 25 juin | Évaluation sur 200 questions atteinte, revue de sécurité, tests de bout en bout |
| Stabilisation | 28 → 30 juin | Corrections uniquement, recette sur staging, étiquette `v2.0.0` |

## 3. Contrats à fixer ensemble en S1

Les trois contrats sont écrits pendant S1 et validés par les trois personnes. Ensuite, personne n'attend
personne : le panneau avance sur une fausse API, l'IA sur un script local.

| Contrat | Contenu | Rédigé par |
| :--- | :--- | :--- |
| API interne du service d'IA | Requête (question, contexte autorisé), réponse (texte, sources, confiance), erreurs, délais | Stéphane |
| API publique de conversation | `POST /assistant/chat` en streaming (SSE), historique, avis, admin du corpus | Stéphane et Sass-1 |
| Format d'affichage | Comment une source est citée, cas « je ne sais pas », messages d'erreur | Matino |

Le résultat est consigné dans une fiche de décision `docs/decisions/D-005-contrats-api-assistant.md`.

## 4. Tâches par personne

Chaque ligne correspond à une fiche (issue) GitHub, créée avec le modèle « Tâche ». L'identifiant (S-1,
ST-2, M-3…) est repris dans le titre de la fiche et dans le nom de la branche, par exemple
`feature/assistant-st2-streaming`. La colonne « Couches » indique les parties du code touchées.

### Sass-1 — Corpus, avis et évaluation (+ coordination)

| ID | Tâche | Couches | Sprint | Critère de réussite |
| :--- | :--- | :--- | :--- | :--- |
| S-1 | Inventaire du corpus : règlement, calendrier académique, programmes, procédures, avec l'accord de l'ESIH pour chaque document | IA | S1 | Liste validée, documents rangés avec leur source et leur date |
| S-2 | Ingestion et découpage des documents (`ai/ingest`) avec métadonnées (titre, section, lien, date) | IA | S1–S2 | Un document ajouté est découpé et retrouvable |
| S-3 | Administration du corpus : tables, API (ajout, retrait, réindexation, statistiques) et écran admin | Backend, frontend | S2–S3 | Un administrateur gère le corpus sans aide ; chaque action est au journal d'audit |
| S-4 | Avis pouce haut/bas : table, API, boutons dans le panneau, statistiques dans l'écran admin | Backend, frontend | S3 | Les avis remontent dans les statistiques du corpus |
| S-5 | Jeu de 200 questions et script d'évaluation ; version courte (20 questions) dans la CI | IA | S3–S4 | Exactitude ≥ 70 %, fidélité aux sources ≥ 90 % |
| S-6 | Remplacer l'image d'accueil générée par IA dès que la photo autorisée est reçue | Frontend | Dès réception | Plus aucune image générée par IA sur le portail |

**Coordination :** animer les points de sprint, obtenir les validations de l'ESIH (nom de M. Latouche, logo,
photo d'accueil, droits sur les documents du corpus), préparer la recette et la version `v2.0.0`.

### Stéphane — Conversation

| ID | Tâche | Couches | Sprint | Critère de réussite |
| :--- | :--- | :--- | :--- | :--- |
| ST-1 | PostgreSQL + pgvector en local (Docker) et sur staging ; la CI teste les migrations sur PostgreSQL | Backend | S1 | `alembic upgrade head` passe sur une base PostgreSQL vide |
| ST-2 | Service d'IA cloisonné : conteneur séparé, appelé uniquement par le backend, avec délai maximal | Backend, IA | S2 | Le service d'IA n'a accès ni à la base des utilisateurs ni à Internet |
| ST-3 | Génération : réponse en français, citations, aveu d'ignorance, ton de M. Latouche | IA | S2–S3 | Aucune réponse sans source ; « je ne sais pas » quand rien n'est trouvé |
| ST-4 | API de conversation `POST /assistant/chat` en streaming | Backend | S2–S3 | Tests d'intégration et de droits (un étudiant ne voit que ses conversations) |
| ST-5 | Routage : questions personnelles → mode à règles V1 ; questions sur les documents → IA | IA, backend | S3 | Les tests V1 de l'assistant passent toujours |
| ST-6 | Historique des conversations : tables, API, liste dans le panneau et bouton « Effacer mon historique » | Backend, frontend | S3 | Après suppression, plus rien ne s'affiche, même après rechargement |
| ST-7 | Écran d'administration des matières (création et modification unitaires ; l'API existe déjà) | Frontend | S4 | Plus besoin du CSV pour corriger une matière |

### Matino — Recherche, panneau et sécurité de l'IA

| ID | Tâche | Couches | Sprint | Critère de réussite |
| :--- | :--- | :--- | :--- | :--- |
| M-1 | Maquette du panneau de conversation V2 sur une fausse API (réponse progressive, sources, « je ne sais pas ») | Frontend | S1 | Démontrable en revue de sprint sans backend |
| M-2 | Choix du modèle et des embeddings : comparer 3 modèles ouverts sur 30 questions | IA | S1–S2 | D-001 mis à jour, choix justifié par des chiffres |
| M-3 | Recherche dans le corpus (pgvector + mots-clés) | IA, backend | S2 | Pour 30 questions test, le bon passage est dans les 5 premiers résultats au moins 8 fois sur 10 |
| M-4 | Panneau branché sur la vraie API : streaming, cartes de sources cliquables, accessibilité (clavier, lecteur d'écran) | Frontend | S2–S3 | Fonctionne sur mobile et ordinateur, en mode clair et sombre, au clavier |
| M-5 | Protection contre l'injection d'instructions ; plafonds d'usage par utilisateur et limites de tentatives sur connexion et inscription | IA, backend | S3 | 20 tentatives d'injection neutralisées ; au-delà du plafond, réponse 429 avec un message clair |
| M-6 | Hérité de la V1 : congés et jours fériés (table, décalage des blocs et des examens, écran admin) | Backend, frontend | S2–S4 | Un jour férié décale le bloc, l'intra et le final ; tests à jour |

### Tâches partagées (S4)

| ID | Tâche | Qui |
| :--- | :--- | :--- |
| T-1 | Journée des finaux avec heure et salle par matière (hérité V1) : le premier qui se libère en S4 la prend | Libre |
| T-2 | Tests de bout en bout dans la CI : chacun écrit ceux de ses fonctionnalités (connexion, emploi du temps, M. Latouche, déconnexion…) | Les trois |
| T-3 | Revue de sécurité de la V2 : checklist de `docs/security`, chacun relit une partie qu'il n'a pas écrite | Les trois |

## 5. Dépendances à surveiller

- **M-4 dépend de ST-4**, qui dépend de ST-2 et ST-3 : si l'API prend du retard, le panneau continue sur la fausse API de M-1.
- **S-2 et M-3 dépendent de ST-1** (pgvector) : en attendant, travailler sur une base locale.
- **S-4 dépend de M-4** pour l'emplacement des boutons dans le panneau : se mettre d'accord en S2.
- **S-1 dépend de l'ESIH** : demander les documents et les autorisations dès maintenant, c'est le risque n° 1 du calendrier.

## 6. Décisions à prendre avant le 3 mai

À trancher ensemble (voir [D-001](decisions/D-001-open-decisions-v0-v1.md)) :

1. Matériel pour l'IA : poste avec carte graphique ou calcul externe ponctuel (échéance 31 mars 2027).
2. Modèle et embeddings : cadre de la comparaison M-2 (échéance 30 avril 2027).
3. Durée de conservation des conversations et contenu des journaux.
4. Confirmation du nom **M. Latouche** par le comité ARIS.
