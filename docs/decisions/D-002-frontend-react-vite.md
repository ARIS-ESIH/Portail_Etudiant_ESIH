# D-002 — Choix de ReactJS + Vite pour le frontend

- **Identifiant :** D-002
- **Date et participants :** 2026-12-14 — Chef de projet / Équipe Software & AI
- **Statut :** Validé

## Contexte
La documentation initiale (section 3.1) proposait Next.js (React) pour l'interface web. L'équipe souhaite utiliser **ReactJS** (SPA légère avec Vite + React Router + TypeScript) afin de simplifier l'architecture et le déploiement statique.

## Options étudiées
### Option A — Next.js (SSR)
- **Avantages :** Rendu côté serveur intégré.
- **Inconvénients :** Complexité supplémentaire (serveur Node en production, séparation Server/Client components) pour un portail authentifié.

### Option B — ReactJS + Vite + React Router + TypeScript
- **Avantages :** Build statique ultra-léger servi par Nginx/Caddy, prise en main rapide par tous les membres d'ARIS, proxy `/api` simple en développement, évolution naturelle vers la PWA en V3 (ex. `vite-plugin-pwa`).
- **Inconvénients :** Pas de SSR natif (peu pénalisant car les pages utiles du portail sont derrière authentification).

## Décision
Retenir **ReactJS + Vite + TypeScript + React Router** pour le dossier `frontend/`.

## Conséquences
- L'image Docker frontend sert uniquement des fichiers statiques optimisés (`dist/`) via Nginx Alpine.
- Les variables d'environnement côté client utilisent le préfixe `VITE_`.
- En V3, la PWA sera ajoutée via `vite-plugin-pwa` et un service worker dédié.

## Date de réexamen
Fin du pilote V1 (avril 2027).

