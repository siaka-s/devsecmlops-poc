# POC — Architecture DevSecMLOps unifiée pour PME

Service d'alerte précoce sur le risque d'abandon des apprenantes d'un programme de formation
numérique (cas DigiFemmes), industrialisé par un pipeline unique qui
sécurise, entraîne, valide, construit et déploie, pour les changements de code comme de données.

| Dossier / fichier | Rôle |
|---|---|
| `app/` | API FastAPI (`/predict`, `/health`, `/docs`) |
| `ml/` | Validation (Pandera), entraînement, évaluation, registre MLflow |
| `dvc.yaml`, `params.yaml` | Pipeline d'entraînement rejouable (`dvc repro`) |
| `seuils.yaml` | Règles de promotion : seuil absolu + tolérance face au champion |
| `tests/` | Tests de l'API, des données et du modèle |
| `.github/workflows/` | Pipeline unifié, retour arrière, sonde de disponibilité |
| `deploy/` | Docker Compose, Caddy, script de déploiement restreint, surveillance |
| `monitoring/` | Rapport de dérive Evidently |
| `scripts/` | Fabrication des versions de données, simulateur de trafic, mesure d'interruption |
| `requirements-*.in` / `.txt` | Dépendances directes / fichiers verrouillés avec empreintes |

Mise en œuvre : voir `GUIDE.md`. Évaluation : voir `SCENARIOS.md`.

Données : **synthétiques** (`scripts/generer_cohortes.py`), calquées sur la structure des feuilles de présence
et de l'activité Moodle : présences et retards des 4 premières semaines, devoirs rendus, connexions, quiz.
Aucune donnée réelle d'apprenante. Le service est une aide à la décision pour l'équipe pédagogique.
