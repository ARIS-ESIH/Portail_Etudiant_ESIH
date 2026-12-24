# D-003 — Emploi du temps en mode intensif

- **Identifiant :** D-003
- **Date et participants :** 2026-12-24 — Équipe Software & AI (ARIS)
- **Statut :** Validé

## Contexte
L'emploi du temps initial de la V1 était une grille hebdomadaire récurrente (jour, heure, salle). Il ne
correspond pas au fonctionnement réel de l'ESIH :

- 4 niveaux : L1 (plusieurs sections, actuellement L1A et L1B), L2, L3, L4 (aussi appelé Master 1) ;
- chaque classe occupe une salle attitrée ;
- les cours ont lieu du lundi au vendredi de 8 h à 14 h : deux matières en parallèle, 3 h chacune par jour,
  sur un créneau fixe pendant tout le bloc ;
- une matière de 30 h dure 2 semaines (intra le 1er vendredi, final le 2e) ; une matière de 60 h dure
  4 semaines (intra à la fin de la 2e semaine, final à la fin de la 4e) ;
- l'intra se fait en classe ou sous forme de devoir à rendre le lundi suivant ;
- le final est une journée complète d'examens, tous niveaux mélangés dans plusieurs salles.

## Options étudiées
### Option A — Stocker chaque séance
- **Avantages :** exceptions faciles (séance déplacée, annulée).
- **Inconvénients :** des centaines de lignes par classe, saisie lourde, risque d'incohérence.

### Option B — Stocker la matière et calculer les séances
- **Avantages :** une ligne par matière ; intra, final et avancement toujours cohérents ; import CSV simple.
- **Inconvénients :** les exceptions ponctuelles passent par une note de changement (V1).

## Décision
Option B. Table `course_modules` (classe, matière, professeur, lundi de début, 30 ou 60 h, créneau, forme de
l'intra, salle du final facultative, note de changement) et colonne `promotions.room`. Les séances sont calculées
par `backend/app/modules/timetable/service.py`. Un jour de final, la classe ne suit aucun cours.

## Conséquences
- Migration `0004_intensive_timetable` : suppression de `timetable_entries`.
- L'import CSV prend une ligne par matière ; deux matières qui se chevauchent sur un créneau sont refusées.
- Non géré en V1 : congés et jours fériés, heure et salle propres à chaque épreuve finale.

## Date de réexamen
Après le pilote V1 (avril 2027).
