# Guide de contribution & Flux de travail (Chapitre 8)

## 1. Rythme de travail
- **Sprints de 2 semaines** : planification le premier lundi, point rapide 2x/semaine, revue et rétrospective le dernier vendredi.
- **Facteur bus :** au moins 3 personnes connaissent chaque module.
- **Tableau de suivi unique :** `À faire` → `En cours` → `En revue` → `Terminé`.

## 2. Flux Git et conventions
1. Chaque tâche dispose d'une fiche (objectif + critères de réussite).
2. Créer une branche depuis `develop` (ou `main` en phase V0) avec un nom explicite :
   - `feature/<module>-<description>` (ex: `feature/announcements-targeting`)
   - `fix/<module>-<description>`
   - `chore/<description>`
   - `docs/<description>`
3. **Messages de commit (Conventional Commits) :**
   `<type>(<portée>): <résumé concis>`
   - Types : `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`, `security`
   - Exemple : `feat(auth): add argon2id password hashing and email verification`
4. Ouvrir une Pull Request : la CI exécute automatiquement les tests, le lint et l'audit des dépendances.
5. **Revue obligatoire** par au moins un membre (incluant une vérification sécurité).

## 3. Définition de « terminé » (Definition of Done — Section 8.3)
- [ ] Le code est relu et fusionné.
- [ ] Les tests automatiques passent (unitaires, intégration et sécurité/RBAC).
- [ ] La fonctionnalité a été testée sur mobile (ou vue mobile responsive).
- [ ] La documentation technique et utilisateur est à jour.
- [ ] Aucun secret ni aucune donnée personnelle réelle n'a été ajouté au dépôt.
- [ ] Le résultat est validé sur l'environnement de test (staging).

