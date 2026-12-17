# Portail Étudiant ESIH — ARIS (Software & AI)

Point d'entrée unique, léger, sécurisé et fiable pour la vie universitaire à l'**École Supérieure d'Infotronique d'Haïti (ESIH)**.

> **Statut actuel :** Version **V1 complète** (fonctionnalités `F1` à `F12`, charte visuelle alignée sur [esih.edu](https://www.esih.edu/), mode clair/sombre, API FastAPI + Frontend ReactJS).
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
| **Étudiant (L1 Informatique)** | `etudiant@esih.edu` | `PortailESIH#2027` |
| **Enseignant** | `enseignant@esih.edu` | `PortailESIH#2027` |

## Lancer les tests et vérifications

```bash
# Backend : lint + 16 tests unitaires, intégration, sécurité & RBAC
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

## Documentation du projet

- [Analyse & Cahier des charges V1](docs/v1-specifications.md)
- [Modèle de données & Matrice RBAC (V1)](docs/data-model-and-rbac.md)
- [Modèle de menaces & Inventaire des données personnelles](docs/security/threat-model-and-privacy.md)
- [Liste de contrôle de sécurité V1 (Annexe C)](docs/security/security-checklist-v1.md)
- [Journal des décisions (ADR)](docs/decisions/README.md)
- [Conventions Git, code & Définition de « terminé »](docs/contributing.md)
