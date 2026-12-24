# D-004 — Nom et périmètre de l'assistant : M. Latouche

- **Identifiant :** D-004
- **Date et participants :** 2026-12-24 — Équipe Software & AI (ARIS)
- **Statut :** Proposé (nom à confirmer par le comité ARIS)

## Contexte
Le brief UI premium prévoyait un nom provisoire « Demander à … ». L'équipe propose **M. Latouche**.

## Décision
- Nom affiché : « Demander à M. Latouche » ; en-tête du panneau : « M. Latouche — Assistant du Portail Étudiant ESIH ».
- Avatar : portrait fourni par l'équipe (jeune homme souriant à lunettes), recadré en rond
  (`frontend/public/images/latouche-128.webp` et `latouche-256.webp`), affiché par
  `frontend/src/components/LatoucheAvatar.tsx`. Il remplace l'icône d'étincelle, trop proche d'autres assistants.
- **V1 :** assistant à règles, sans modèle d'IA, limité aux données autorisées de l'utilisateur connecté, avec
  liens vers les sources et mention « peut faire des erreurs ».
- **V2 :** RAG sur les documents publics (voir [roadmap](../roadmap-v2-v3.md)) ; le mode à règles reste le repli
  pour les questions personnelles.

## Conséquences
- Le nom apparaît uniquement dans le frontend ; le changer ne touche que `AssistantWidget.tsx` et `HomePage.tsx`.
- La ligne « Nom de l'assistant IA » de D-001 passe à « Proposé ».

## Date de réexamen
Avant l'annonce publique de la V2 (mai 2027).
