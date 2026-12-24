# D-001 — Décisions à prendre avant/pendant le démarrage V1 (Chapitre 9)

- **Identifiant :** D-001
- **Date :** 2026-12-14
- **Statut :** En cours de validation (Comité ARIS & ESIH)

| Décision | Options | Impact V1 | Statut |
| :--- | :--- | :--- | :--- |
| **Hébergement** | Serveur dans les locaux de l'ESIH (onduleur + sauvegarde externe) ou VPS cloud | Déploiement staging & prod V1 | À décider |
| **Nom de domaine & expédition d'emails** | Sous-domaine de l'ESIH (ex: `portail.esih.edu`) ou domaine propre ARIS | `DOMAIN`, `ALLOWED_EMAIL_DOMAINS`, SMTP/SPF/DKIM | À décider |
| **Calendrier académique** | Réception du calendrier officiel ESIH (examens, vacances) | Ajustement des étapes et du gel V1 | À décider |
| **Accord ESIH sur les données et annonces** | Accord écrit, périmètre précis, interlocuteur désigné | Import promotions, emplois du temps CSV, annonces officielles | À décider |
| **Nom de l'assistant IA** | Proposé : **M. Latouche** (voir [D-004](D-004-assistant-m-latouche.md)) ; confirmation par le comité ARIS | Préparation V2 | Proposé |
| **Matériel pour l'assistant IA** | Poste GPU (16 Go VRAM) ou calcul externe ponctuel | Préparation V2 | À décider |
| **Modèle d'IA & embeddings** | Comparaison 3 modèles ouverts (Mistral, Qwen, Gemma, Llama ; BGE/E5) | Tâche M-3 (V2, voir [plan-v2.md](../plan-v2.md)) | À décider |
| **Module de notes** | Activer, reporter ou abandonner selon accord ESIH | V3 | À décider |
| **Accès au code** | Dépôt privé ou ouverture partielle en licence libre | V4 | À décider |
| **BlindChat** | Rester en réserve ou confier à DeepLow Lab / SV DATCORE | Hors V1 | En réserve |

