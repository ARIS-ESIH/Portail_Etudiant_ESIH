# Portail Étudiant ESIH — Brief UI Premium et Assistant IA

Document de référence produit et UX pour l'évolution du Portail Étudiant ESIH (équipe Software & AI — club ARIS).

## Hiérarchie de marque

1. **ESIH** (identité principale, logo, couleurs institutionnelles)
2. **Portail Étudiant** (nom de la plateforme)
3. **Projet réalisé par l'équipe Software & AI du club ARIS** (crédit projet en pied de page)

## Axes livrés

- **Phase 1 — Fondation** : palette institutionnelle ESIH, logo/blason ESIH, hiérarchie typographique éditoriale, navigation bureau regroupée (destinations + actions système), en-tête mobile compact avec tiroir latéral accessible, états harmonisés (squelettes, vide, erreur avec réessai, hors ligne) et support `prefers-reduced-motion`.
- **Phase 2 — Page publique** : hero éditorial illustré (image provisoire générée par IA, à remplacer par une photographie authentique validée par l'ESIH), titre court, description concise (≤ 2 phrases), 2 actions principales, barre d'entrée « Demander à ... », grille de services différenciés et pied de page institutionnel renforcé.
- **Phase 3 — Tableau de bord étudiant** : vue personnalisée après connexion (bonjour + promotion, prochaine session avec compte à rebours, changements d'emploi du temps, annonces récentes, prochains examens/échéances, ressources récentes, clubs, accès direct à l'assistant IA).
- **Phase 4 — Assistant M. Latouche (« Demander à M. Latouche », nom proposé, voir [D-004](decisions/D-004-assistant-m-latouche.md))** : endpoint backend sécurisé `/api/v1/assistant/ask` ancré uniquement sur les données autorisées de l'utilisateur connecté, sources vérifiables cliquables, mention claire des limites, raccourci clavier `Ctrl+J`, feuille mobile et panneau bureau.
- **Phase 5 — Recherche globale, notifications et vérification** : recherche instantanée dès 2 caractères avec historique, recherches fréquentes, cours + annonces + examens + ressources + clubs + pages utiles ; notifications typées et datées ; suite de tests backend + vérification TypeScript/build frontend.

