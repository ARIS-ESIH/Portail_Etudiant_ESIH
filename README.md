# Portail Étudiant ESIH — ARIS (Software & AI)

Point d'entrée unique, léger, sécurisé et fiable pour la vie universitaire à l'**École Supérieure d'Infotronique d'Haïti (ESIH)**.

> **Statut actuel :** Version **V1 complète** (fonctionnalités `F1` à `F12`, emploi du temps en mode intensif, assistant **M. Latouche** à règles, interface premium ESIH avec mode clair/sombre, API FastAPI + Frontend ReactJS).
> **Prochaine étape :** V2 (assistant RAG) et V3 (PWA, créole, notifications poussées) à trois — voir la [feuille de route](docs/roadmap-v2-v3.md).
> Document de référence : [ARIS_Portail_Etudiant_Documentation.pdf](ARIS_Portail_Etudiant_Documentation.pdf)

## Architecture du monorepo

```text
.
├── backend/              # API FastAPI (Python), modulaire par domaine (/api/v1), Alembic, Pytest
├── frontend/             # Interface ReactJS (Vite, React Router, TypeScript, CSS sobre mobile-first)
├── infra/                # Dockerfiles, Nginx SPA, Caddy (HTTPS & en-têtes de sécurité)
├── docs/                 # Spécifications V1, modèle de données, RBAC, sécurité, journal de décisions
├── .github/workflows/    # Intégration continue (Ruff, Pytest, TypeScript, Vite build, audits)
├── docker-compose.yml    # Déploiement complet conteneurisé
└── .env.example          # Modèle de variables d'environnement (aucun secret dans Git)
```

*(Le dossier `ai/` sera ajouté à partir de la V2 pour l'assistant IA RAG.)*

## Lancer le projet en local (aperçu identique en 2 minutes)

### 1. Préparer la configuration

```bash
cp .env.example .env
```

> **Sans PostgreSQL local :** dans `.env`, remplace `DATABASE_URL=...` par `DATABASE_URL=sqlite+aiosqlite:///./aris_local.db` et `STORAGE_LOCAL_PATH=./local_uploads`.

### 2. Lancer le Backend (FastAPI — port `8000`)

```bash
cd backend
uv sync --dev
uv run alembic upgrade head
uv run python -m app.db.seed_demo
uv run uvicorn app.main:app --reload --port 8000
```

### 3. Lancer le Frontend (ReactJS + Vite — port `3000`)

Dans un second terminal :

```bash
cd frontend
npm install
npm run dev
```

*(Si votre réseau bloque IPv6 sur npm, préfixez `npm install` par `NODE_OPTIONS="--dns-result-order=ipv4first --no-network-family-autoselection"`.)*

### 4. Accéder au portail

- **Portail web ReactJS :** `http://localhost:3000`
- **Documentation interactive de l'API (Swagger) :** `http://localhost:8000/api/v1/docs`
- **Route de santé :** `http://localhost:8000/api/v1/health`

### Comptes de démonstration (générés par `seed_demo`)

| Rôle | Adresse | Mot de passe |
| :--- | :--- | :--- |
| **Étudiant (L1A)** | `etudiant@esih.edu` | `PortailESIH#2027` |
| **Enseignant** | `enseignant@esih.edu` | `PortailESIH#2027` |

Le jeu de démonstration crée les classes L1A, L1B, L2, L3 et L4 (Master 1) avec leur salle, et un planning
intensif positionné autour de la date du jour.

**Administrateur :** il n'y a pas de compte admin de démonstration, car un administrateur doit avoir la double
authentification. Créez-le (avec sa 2FA) par :

```bash
cd backend
uv run python -m app.cli.create_admin --email admin.demo@esih.edu --name "Administration ESIH"
```

Ajoutez la clé affichée dans une application d'authentification, puis connectez-vous avec le code à 6 chiffres.

## Emploi du temps intensif

Chaque classe a une salle attitrée. Une matière occupe un créneau fixe (8 h – 11 h ou 11 h – 14 h) pendant
2 semaines (30 h) ou 4 semaines (60 h) ; l'intra a lieu le vendredi de mi-parcours (en classe ou devoir à
rendre le lundi), le final le dernier vendredi (journée complète, niveaux mélangés). Les séances sont calculées
à partir des matières : voir [D-003](docs/decisions/D-003-emploi-du-temps-intensif.md).

Import par l'administration (onglet **Planning intensif** de la page Admin), une ligne par matière :

```csv
course_code,course_title,teacher_name,start_date,hours,slot,intra_mode
INF101,Algorithmique,Prof. Marie Joseph,2027-01-04,30,matin,examen
MAT101,Mathématiques Discrètes,Prof. Luc Pierre,2027-01-04,30,midi,devoir
```

## Lancer les tests et vérifications

```bash
# Backend : lint + tests unitaires, intégration, sécurité & RBAC
cd backend
uv run ruff check app tests
uv run pytest -v

# Frontend : vérification TypeScript + build de production
cd frontend
npm run typecheck
npm run build
```

## Déploiement avec Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

Pour la production (HTTPS, antivirus, sauvegardes chiffrées, premier administrateur), suivre le guide
[Mise en production et exploitation](docs/exploitation.md).

## Documentation du projet

- [Analyse & Cahier des charges V1](docs/v1-specifications.md)
- [Modèle de données & Matrice RBAC (V1)](docs/data-model-and-rbac.md)
- [Modèle de menaces & Inventaire des données personnelles](docs/security/threat-model-and-privacy.md)
- [Liste de contrôle de sécurité V1 (Annexe C)](docs/security/security-checklist-v1.md)
- [Mise en production et exploitation](docs/exploitation.md)
- [Pilote V1 : protocole, questionnaire, modèle de rapport](docs/pilote-v1/protocole.md)
- [Journal des décisions (ADR)](docs/decisions/README.md)
- [Conventions Git, code & Définition de « terminé »](docs/contributing.md)
- [Feuille de route V2 / V3](docs/roadmap-v2-v3.md) et [répartition des tâches de la V2](docs/plan-v2.md)
- [Brief UI premium & assistant M. Latouche](docs/brief-ui-premium-assistant-ia.md)
