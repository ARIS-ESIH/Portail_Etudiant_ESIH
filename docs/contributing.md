# Guide de contribution & Flux de travail (Chapitre 8)

## 1. Rythme de travail
- **Sprints de 2 semaines** : planification le premier lundi, point rapide 2x/semaine, revue et rétrospective le dernier vendredi.
- **Facteur bus :** au moins 3 personnes connaissent chaque module.
- **Tableau de suivi unique :** `À faire` → `En cours` → `En revue` → `Terminé`.

## 2. Flux Git et conventions
1. Chaque tâche dispose d'une fiche (objectif + critères de réussite).
2. Créer une branche depuis `develop` avec un nom explicite (`main` ne reçoit que des versions validées) :
   - `feature/<module>-<description>` (ex: `feature/announcements-targeting`)
   - `fix/<module>-<description>`
   - `chore/<description>`
   - `docs/<description>`
3. **Messages de commit (Conventional Commits) :**
   `<type>(<portée>): <résumé concis>`
   - Types : `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`, `security`
   - Exemple : `feat(auth): add argon2id password hashing and email verification`
4. Ouvrir une Pull Request : la CI exécute automatiquement les tests, le lint et l'audit des dépendances.
5. **Revue obligatoire** par au moins un membre (incluant une vérification sécurité). Le binôme de relecture de la piste concernée est sollicité en priorité (voir [roadmap-v2-v3.md](roadmap-v2-v3.md#4-pistes-de-travail)).
6. Fusion par « Squash and merge » une fois la CI verte et la revue approuvée.

## 3. Définition de « terminé » (Definition of Done — Section 8.3)
- [ ] Le code est relu et fusionné.
- [ ] Les tests automatiques passent (unitaires, intégration et sécurité/RBAC).
- [ ] La fonctionnalité a été testée sur mobile (ou vue mobile responsive).
- [ ] La documentation technique et utilisateur est à jour.
- [ ] Aucun secret ni aucune donnée personnelle réelle n'a été ajouté au dépôt.
- [ ] Le résultat est validé sur l'environnement de test (staging).

## 4. Protection des branches (GitHub)

À configurer une fois par un administrateur du dépôt (`Settings` → `Branches` → `Add rule`) :

| Branche | Règles |
| :--- | :--- |
| `main` | PR obligatoire, 1 approbation minimum, CI verte (`Backend`, `Frontend`), pas de push direct ni de force-push |
| `develop` | PR obligatoire, 1 approbation minimum, CI verte |

Flux : `feature/...` → PR vers `develop` → en fin de version, PR `develop` → `main` puis étiquette (`v2.0.0`, `v3.0.0`).

## 5. Vérifications locales avant d'ouvrir une PR

```bash
# Backend
cd backend
uv run ruff check app tests
uv run pytest

# Si le modèle de données change : créer et tester la migration
uv run alembic revision -m "description"
uv run alembic upgrade head

# Frontend
cd frontend
npm run typecheck
npm run build
```

## 6. Répartition des rôles

| Personne | Piste | Relit |
| :--- | :--- | :--- |
| Sass-1 | A — IA, coordination | Frontend (Matino) |
| Stéphane | B — Backend & données | IA (Sass-1) |
| Matino | C — Frontend & expérience | Backend (Stéphane) |

Détail des tâches de la V2 : [plan-v2.md](plan-v2.md). Pistes et périmètres : [roadmap-v2-v3.md](roadmap-v2-v3.md).
