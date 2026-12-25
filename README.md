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

## Lancer le projet en local (Windows, macOS, Linux)

### 0. Prérequis (une seule fois)

| Outil | Windows (PowerShell) | macOS / Linux |
| :--- | :--- | :--- |
| Git | [git-scm.com](https://git-scm.com/download/win) | déjà installé ou via le gestionnaire de paquets |
| uv (gère Python tout seul) | `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Node.js 22 LTS | installateur sur [nodejs.org](https://nodejs.org/) | [nodejs.org](https://nodejs.org/) ou nvm |

Pas besoin d'installer Python ni PostgreSQL : uv télécharge la bonne version de Python, et la configuration
locale utilise SQLite. Après l'installation de uv ou de Node.js, **fermer et rouvrir le terminal**.

### 1. Préparer la configuration

```bash
# macOS / Linux
cp .env.example .env
```

```powershell
# Windows (PowerShell)
Copy-Item .env.example .env
```

Les valeurs par défaut fonctionnent telles quelles en local (base SQLite `backend/aris_local.db`, fichiers
téléversés dans `backend/local_uploads`).

### 2. Lancer le Backend (FastAPI — port `8000`)

Identique sous Windows (PowerShell) et macOS/Linux :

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

**Sous Windows, si PowerShell refuse de lancer `npm`** (« l'exécution de scripts est désactivée sur ce
système »), autoriser les scripts pour votre compte uniquement, une seule fois :

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

*(Si votre réseau bloque IPv6 sur npm : `NODE_OPTIONS="--dns-result-order=ipv4first" npm install` sous
macOS/Linux, ou `$env:NODE_OPTIONS="--dns-result-order=ipv4first"; npm install` sous PowerShell.)*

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

### Tester le compte administrateur (pour l'équipe)

Il n'y a pas de compte administrateur partagé dans le dépôt : un administrateur doit avoir la double
authentification (2FA), et chaque membre de l'équipe crée le sien sur sa machine, dans sa propre base locale.

1. Lancer le backend une première fois (étapes ci-dessus), puis créer son administrateur :

   ```bash
   cd backend
   uv run python -m app.cli.create_admin --email prenom.admin@esih.edu --name "Prénom (admin)"
   ```

   L'adresse doit finir par `@esih.edu`, mais elle n'a pas besoin d'exister : en local, aucun courriel n'est
   envoyé. Le script demande un mot de passe (10 caractères minimum, il ne s'affiche pas pendant la saisie),
   puis affiche une **clé 2FA**.

   Sous Windows, lancer cette commande dans **PowerShell** ou l'invite de commandes : dans Git Bash, la saisie
   masquée du mot de passe ne fonctionne pas. On peut aussi fournir le mot de passe par une variable :

   ```powershell
   $env:ARIS_ADMIN_PASSWORD="VotreMotDePasse#2027"; uv run python -m app.cli.create_admin --email prenom.admin@esih.edu --name "Prénom (admin)"
   ```

2. Ajouter cette clé dans une application d'authentification sur son téléphone (Google Authenticator, Aegis,
   2FAS, Microsoft Authenticator… : « Saisir une clé de configuration »).
   Sans téléphone sous la main, le code du moment s'obtient aussi par :

   ```bash
   uv run python -c "import pyotp; print(pyotp.TOTP('COLLER_LA_CLÉ_ICI').now())"
   ```

3. Se connecter sur http://localhost:3000/connexion avec l'adresse, le mot de passe et le code à 6 chiffres
   (il change toutes les 30 secondes). Le menu **Admin** apparaît : comptes et rôles, import du planning
   intensif (CSV), retours des étudiants et journal d'audit. Les boutons **Modifier** et **Archiver** des
   annonces sont aussi disponibles.

Clé perdue ? Relancer la même commande : elle génère une nouvelle clé pour le compte existant.

Sur un serveur partagé (staging, production), chaque personne a **son propre** compte administrateur, créé
de la même façon : ne jamais partager un compte, sinon le journal d'audit ne dit plus qui a fait quoi.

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
cd ../frontend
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
