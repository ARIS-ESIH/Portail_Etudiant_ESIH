# Plan de la V2 : répartition des tâches

**Période :** 3 mai → 30 juin 2027 · **Équipe :** Stéphane, Matino, Sass-1
**Objectif de la V2 :** M. Latouche répond aux questions sur les documents publics de l'ESIH, en citant ses
sources (voir [roadmap-v2-v3.md](roadmap-v2-v3.md#2-v2--assistant-ia-3-mai--30-juin-2027)).

## 1. Principe : tout le monde fait un peu de tout

Le travail n'est pas découpé par couche (IA / backend / frontend) mais **par fonctionnalité**. Chacun prend
en charge quelques fonctionnalités de bout en bout : la partie IA, l'API et l'écran. Résultat :

- chacun touche à l'IA, au backend et au frontend pendant la V2 ;
- une fonctionnalité a un seul porteur, qui sait quand elle est terminée ;
- personne n'est indispensable : les trois connaissent l'ensemble du code.

Les fondations sont posées d'abord ; **Sass-1 intervient surtout en fin de version pour la touche finale**
(réglage de l'IA, finitions, sécurité, recette). En début de version, Sass-1 coordonne et relit les PR, ce
qui lui donne une vue complète du code avant les finitions.

| Personne | Fonctionnalités portées | Quand |
| :--- | :--- | :--- |
| **Stéphane** | La conversation : base PostgreSQL + pgvector, ingestion des documents, service d'IA, génération des réponses, API en streaming, historique | S1 → S3 |
| **Matino** | Le corpus et la recherche : inventaire des documents, choix du modèle, recherche, panneau de conversation, administration du corpus, jours fériés | S1 → S3 |
| **Sass-1** | La touche finale : avis des étudiants, protection de l'IA, évaluation et réglage, finitions de M. Latouche, revue de sécurité, recette et version `v2.0.0` | Coordination dès S1, tâches en S3 → stabilisation |

**Relecture :** chaque PR est relue par l'une des deux autres personnes, en alternant, pour que chacun
voie passer le code de tout le monde. Sass-1 relit en priorité pendant S1 et S2. Une PR qui modifie un
contrat d'API (section 3) est relue par les deux autres.

## 2. Calendrier des sprints

| Sprint | Dates | Ce qui doit être prêt à la fin |
| :--- | :--- | :--- |
| S1 | 3 → 14 mai | Contrats d'API figés, corpus inventorié, PostgreSQL + pgvector en place, maquette du panneau |
| S2 | 17 → 28 mai | Première réponse de bout en bout (question → recherche → réponse avec sources), même imparfaite |
| S3 | 31 mai → 11 juin | Streaming, historique, admin du corpus, jours fériés ; début des avis et de la protection de l'IA |
| S4 | 14 → 25 juin | Touche finale : évaluation sur 200 questions atteinte, finitions, revue de sécurité, tests de bout en bout |
| Stabilisation | 28 → 30 juin | Corrections uniquement, recette sur staging, étiquette `v2.0.0` |

## 3. Contrats à fixer ensemble en S1

Les trois contrats sont écrits pendant S1 et validés par les trois personnes. Ensuite, personne n'attend
personne : le panneau avance sur une fausse API, l'IA sur un script local.

| Contrat | Contenu | Rédigé par | Validé par |
| :--- | :--- | :--- | :--- |
| API interne du service d'IA | Requête (question, contexte autorisé), réponse (texte, sources, confiance), erreurs, délais | Stéphane | Matino, Sass-1 |
| API publique de conversation | `POST /assistant/chat` en streaming (SSE), historique, avis, admin du corpus | Stéphane | Matino, Sass-1 |
| Format d'affichage | Comment une source est citée, cas « je ne sais pas », messages d'erreur | Matino | Stéphane, Sass-1 |

Le résultat est consigné dans une fiche de décision `docs/decisions/D-005-contrats-api-assistant.md`.

## 4. Tâches par personne

Chaque ligne correspond à une fiche (issue) GitHub, créée avec le modèle « Tâche ». L'identifiant (ST-1,
M-3, S-2…) est repris dans le titre de la fiche et dans le nom de la branche, par exemple
`feature/assistant-st4-streaming`. La colonne « Couches » indique les parties du code touchées.

### Stéphane — Conversation

| ID | Tâche | Couches | Sprint | Critère de réussite |
| :--- | :--- | :--- | :--- | :--- |
| ST-1 | PostgreSQL + pgvector en local (Docker) et sur staging ; la CI teste les migrations sur PostgreSQL | Backend | S1 | `alembic upgrade head` passe sur une base PostgreSQL vide |
| ST-2 | Ingestion et découpage des documents (`ai/ingest`) avec métadonnées (titre, section, lien, date) | IA | S1–S2 | Un document ajouté est découpé et retrouvable |
| ST-3 | Service d'IA cloisonné : conteneur séparé, appelé uniquement par le backend, avec délai maximal | Backend, IA | S2 | Le service d'IA n'a accès ni à la base des utilisateurs ni à Internet |
| ST-4 | Génération : réponse en français, citations, aveu d'ignorance | IA | S2–S3 | Aucune réponse sans source ; « je ne sais pas » quand rien n'est trouvé |
| ST-5 | API de conversation `POST /assistant/chat` en streaming | Backend | S2–S3 | Tests d'intégration et de droits (un étudiant ne voit que ses conversations) |
| ST-6 | Routage : questions personnelles → mode à règles V1 ; questions sur les documents → IA | IA, backend | S3 | Les tests V1 de l'assistant passent toujours |
| ST-7 | Historique des conversations : tables, API, liste dans le panneau et bouton « Effacer mon historique » | Backend, frontend | S3 | Après suppression, plus rien ne s'affiche, même après rechargement |

### Matino — Corpus, recherche et panneau

| ID | Tâche | Couches | Sprint | Critère de réussite |
| :--- | :--- | :--- | :--- | :--- |
| M-1 | Maquette du panneau de conversation V2 sur une fausse API (réponse progressive, sources, « je ne sais pas ») | Frontend | S1 | Démontrable en revue de sprint sans backend |
| M-2 | Inventaire du corpus à partir des documents transmis par l'ESIH (règlement, calendrier académique, programmes, procédures) | IA | S1 | Liste validée, documents rangés avec leur source, leur date et leur autorisation |
| M-3 | Choix du modèle et des embeddings : comparer 3 modèles ouverts sur 30 questions | IA | S1–S2 | D-001 mis à jour, choix justifié par des chiffres |
| M-4 | Recherche dans le corpus (pgvector + mots-clés) | IA, backend | S2 | Pour 30 questions test, le bon passage est dans les 5 premiers résultats au moins 8 fois sur 10 |
| M-5 | Panneau branché sur la vraie API : streaming, cartes de sources cliquables, clavier et lecteur d'écran | Frontend | S2–S3 | Fonctionne sur mobile et ordinateur, en mode clair et sombre, au clavier |
| M-6 | Administration du corpus : tables, API (ajout, retrait, réindexation, statistiques) et écran admin | Backend, frontend | S3 | Un administrateur gère le corpus sans aide ; chaque action est au journal d'audit |
| M-7 | Hérité de la V1 : congés et jours fériés (table, décalage des blocs et des examens, écran admin) | Backend, frontend | S2–S3 | Un jour férié décale le bloc, l'intra et le final ; tests à jour |

### Sass-1 — Touche finale (+ coordination)

**Coordination, dès S1 :** demander à l'ESIH les documents du corpus et leurs autorisations (à faire tout de
suite, c'est le risque n° 1 du calendrier), obtenir les validations (nom de M. Latouche, logo, photo
d'accueil), animer les points de sprint, relire les PR de S1 et S2.

| ID | Tâche | Couches | Sprint | Critère de réussite |
| :--- | :--- | :--- | :--- | :--- |
| S-1 | Avis pouce haut/bas : table, API, boutons dans le panneau, statistiques dans l'écran admin du corpus | Backend, frontend | S3 | Les avis remontent dans les statistiques du corpus |
| S-2 | Protection de l'IA : filtrage des injections d'instructions, plafonds d'usage par utilisateur, limites de tentatives sur connexion et inscription | IA, backend | S3–S4 | 20 tentatives d'injection neutralisées ; au-delà du plafond, réponse 429 avec un message clair |
| S-3 | Évaluation et réglage final : jeu de 200 questions, script d'évaluation (20 questions dans la CI), ajustement de la recherche et des consignes jusqu'aux cibles | IA | S4 | Exactitude ≥ 70 %, fidélité aux sources ≥ 90 % |
| S-4 | Finitions de M. Latouche : ton et formulations, messages d'erreur, accueil du panneau, vérification mobile, mode sombre et accessibilité | IA, frontend | S4 | Parcours complet relu ; aucun texte en anglais ni message technique visible |
| S-5 | Journée des finaux avec heure et salle par matière (hérité V1) et écran d'administration des matières (création et modification unitaires) | Backend, frontend | S4 | Chaque étudiant voit sa salle d'examen ; plus besoin du CSV pour corriger une matière |
| S-6 | Revue de sécurité de la V2 : checklist de `docs/security`, corrections bloquantes | Toutes | S4 | Checklist remplie, aucun problème bloquant ouvert |
| S-7 | Recette sur staging, remplacement de l'image d'accueil générée par IA (si la photo autorisée est reçue), version `v2.0.0` | Toutes | Stabilisation | Recette validée, étiquette `v2.0.0` posée sur `main` |

### Tâche partagée

| ID | Tâche | Qui |
| :--- | :--- | :--- |
| T-1 | Tests de bout en bout dans la CI : chacun écrit ceux de ses fonctionnalités (connexion, emploi du temps, M. Latouche, déconnexion…) | Les trois, au fil des sprints |

## 5. Dépendances à surveiller

- **M-5 dépend de ST-5**, qui dépend de ST-3 et ST-4 : si l'API prend du retard, le panneau continue sur la fausse API de M-1.
- **ST-2 et M-4 dépendent de ST-1** (pgvector) : en attendant, travailler sur une base locale.
- **M-2 dépend de l'ESIH** : la demande de documents (coordination de Sass-1) doit partir avant le 3 mai.
- **La touche finale dépend des fondations** : S-1 a besoin de M-5 et M-6 ; S-3 a besoin de M-4 et ST-4. Toute fonctionnalité de Stéphane ou Matino doit donc être terminée à la fin de S3, sinon la touche finale déborde sur la stabilisation.

## 6. Décisions à prendre avant le 3 mai

À trancher ensemble (voir [D-001](decisions/D-001-open-decisions-v0-v1.md)) :

1. Matériel pour l'IA : poste avec carte graphique ou calcul externe ponctuel (échéance 31 mars 2027).
2. Modèle et embeddings : cadre de la comparaison M-3 (échéance 30 avril 2027).
3. Durée de conservation des conversations et contenu des journaux.
4. Confirmation du nom **M. Latouche** par le comité ARIS.
