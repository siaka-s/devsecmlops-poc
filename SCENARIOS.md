# Scénarios d'évaluation et captures du mémoire

Chaque scénario indique : ce qu'il faut faire, le résultat attendu, la capture à prendre, et la mesure à noter dans le **carnet de mesures** (dernière section).

Conseils pour les captures :
- navigateur en plein écran, zoom à 100 % ;
- un nom de fichier par figure : `fig-5-1.png`, `fig-6-3.png`, etc. ;
- sur Mac : `Cmd+Maj+4` pour une zone, ou `Cmd+Maj+4` puis `Espace` pour une fenêtre entière ;
- **vérifie qu'aucun secret n'apparaît** (mot de passe, clé, jeton) avant de garder une capture.

Ordre conseillé : captures du chapitre 5, puis S1, S2, S5, S6, S9, S3, S4, S10, S12, S7, S8, S11.

---

## Captures du chapitre 5 (installation)

| Figure | Où | Quoi capturer |
|---|---|---|
| 5.1 | VPS | `sudo ufw status verbose` |
| 5.2 | VPS | `docker --version && docker compose version` |
| 5.3 | GitHub | Page d'accueil du dépôt, avec l'arborescence des fichiers |
| 5.4 | Navigateur | `https://memoire-api.DOMAINE/docs` |
| 5.5 | Navigateur | Dans `/docs` : `POST /predict` > *Try it out* > *Execute*, avec la réponse visible |
| 5.6 | Terminal Mac | `git log --oneline -- data/apprenantes.csv.dvc` après le scénario S2 |
| 5.7 | MLflow | `https://memoire-mlflow.DOMAINE` > expérience `devsecmlops-abandon` : liste des exécutions et colonne `f1` |
| 5.8 | MLflow | Onglet **Models** > `abandon-apprenantes` : les versions et l'alias `@champion` |
| 5.9 | GitHub Actions | Exécution du scénario S9 > étape « Tests données et modèle » dépliée (candidat refusé) |
| 5.10 | GitHub Actions | Exécution du scénario S2 : schéma du pipeline avec toutes les étapes au vert |
| 5.11 | GitHub Actions | Exécution de S10 > étape « Rapport complet » de Trivy, ou résumé de l'exécution |
| 5.12 | GitHub | **Settings > Environments > production** : règle de branche `main` et noms des secrets (valeurs masquées) |
| 5.13 | VPS | `cd /opt/devsecmlops-poc && docker compose ps` |
| 5.14 | Navigateur | `https://memoire-api.DOMAINE/health`, avec le cadenas HTTPS visible |
| 5.15 | Navigateur | Rapport HTML Evidently du scénario S11 |

---

## S1 : Modification du code de l'API

Pour mesurer l'interruption du service, lance d'abord, dans un **second terminal** :

```bash
bash scripts/mesurer_interruption.sh https://memoire-api.DOMAINE
```

Puis, dans le premier terminal :

```bash
sed -i '' 's/POC du mémoire/POC du mémoire (S1)/' app/main.py
git commit -am "S1 : modification du code de l'API"
git push
```

- `sed -i ''` modifie le fichier sur place. Sur Mac, `-i` exige un argument vide `''`.
- `git commit -am` enregistre toutes les modifications de fichiers déjà suivis (`-a`), avec un message (`-m`).

**Attendu** : pipeline complet au vert. L'étape 2 indique « réutilisation du champion ».

**Capture 6.1** : le schéma de l'exécution dans Actions.

**À noter** :
- l'heure du commit (`git log -1 --format=%cd`) ;
- la ligne `fin=` dans le résumé de l'étape 4 ;
- l'interruption mesurée par le second terminal. Arrête-le avec `Ctrl+C` après le déploiement.

## S2 : Nouvelle version valide des données

```bash
python scripts/fabriquer_donnees.py v2
dvc add data/apprenantes.csv && dvc push
git commit -am "S2 : données version 2"
git push
```

**Attendu** : entraînement sur toutes les cohortes, dont la nouvelle. F1 du candidat d'environ 0,6756 contre 0,6711 pour le champion. Le candidat fait mieux, il est donc promu (version 2), puis déployé.

**Capture 6.2** : l'étape « Tests données et modèle », avec `6 passed`.

**À noter** : la durée totale de l'exécution, et le délai entre le commit des données et le modèle en service.

## S5 : Données corrompues

```bash
python scripts/fabriquer_donnees.py corrompue
dvc add data/apprenantes.csv && dvc push
git commit -am "S5 : données corrompues"
git push
```

**Attendu** : l'étape « Valider les données (Pandera) » échoue (colonne des devoirs rendus manquante, taux de présence de 140 %, centre inconnu). Aucun entraînement n'a lieu, et le service continue de répondre avec la version 2.

**Capture 6.5** : l'étape de validation dépliée, avec la liste des erreurs.

## S6 : Données dégradées (modèle sous le seuil absolu)

```bash
python scripts/fabriquer_donnees.py degradee
dvc add data/apprenantes.csv && dvc push
git commit -am "S6 : données dégradées"
git push
```

**Attendu** : F1 du candidat d'environ 0,570, sous le seuil de 0,62. Ce lot simule une saisie des abandons très erronée. `test_seuil_absolu` échoue, le candidat est refusé et le champion est conservé.

**Capture 6.6** : l'étape « Tests données et modèle » avec le message `F1 du candidat ... < seuil absolu`.

## S9 : Candidat au-dessus du seuil mais moins bon que le champion

```bash
python scripts/fabriquer_donnees.py baisse-legere
dvc add data/apprenantes.csv && dvc push
git commit -am "S9 : légère baisse de qualité"
git push
```

**Attendu** : F1 d'environ 0,653. Le seuil absolu (0,62) est respecté, mais le candidat est moins bon que le champion (0,6756) de plus de la tolérance. Ce lot simule des abandons qui n'ont pas tous été saisis. `test_pas_moins_bon_que_le_champion` échoue, et le candidat est refusé.

**Captures 6.9 et 5.9** : l'étape de tests avec le message de comparaison au champion.

Puis remets les données valides (le modèle sera de nouveau entraîné et promu) :

```bash
python scripts/fabriquer_donnees.py v2
dvc add data/apprenantes.csv && dvc push
git commit -am "Retour aux données version 2"
git push
```

## S3 : Secret ajouté dans le code

```bash
printf 'API_KEY = "%s"\n' "$(openssl rand -base64 30 | tr -dc 'A-Za-z0-9' | cut -c1-32)" > app/parametres.py
git add app/parametres.py
git commit -m "S3 : secret ajouté par erreur"
git push
```

- `openssl rand -base64 30` produit une suite aléatoire, `tr -dc 'A-Za-z0-9'` ne garde que les lettres et les chiffres, et `cut -c1-32` en garde 32. Le faux secret est donc généré au moment du test : il n'est écrit dans aucun fichier du dépôt, et il ne sert à rien d'autre.

**Attendu** : l'étape Gitleaks échoue, et rien n'est construit ni déployé.

Si GitHub refuse le `git push` lui-même (« push protection »), c'est une protection supplémentaire de GitHub : capture-la aussi, elle est intéressante pour le mémoire.

**Capture 6.3** : l'étape Gitleaks avec la règle détectée.

Puis annule le changement :

```bash
git rm app/parametres.py && git commit -m "S3 : retrait du secret" && git push
```

## S4 : Dépendance avec une vulnérabilité critique

```bash
mkdir -p scenario && printf 'pyyaml==5.3.1\n' > scenario/requirements.txt
git add scenario/requirements.txt && git commit -m "S4 : dépendance vulnérable" && git push
```

**Attendu** : Trivy bloque, car pyyaml 5.3.1 a une vulnérabilité **critique** (CVE-2020-14343) corrigée en 5.4.

**Capture 6.4** : l'étape Trivy avec le tableau de la vulnérabilité.

## S10 : Vulnérabilité non critique

```bash
printf 'requests==2.31.0\n' > scenario/requirements.txt
git commit -am "S10 : vulnérabilité non critique" && git push
```

**Attendu** : Trivy **ne bloque pas**. La vulnérabilité de gravité moyenne apparaît dans le rapport, et le pipeline va jusqu'au déploiement. C'est la logique du garde-fou.

**Capture 6.10** : le résumé ou le rapport Trivy listant la vulnérabilité, et le pipeline au vert.

Puis : `git rm -r scenario && git commit -m "Fin S4/S10" && git push`.

## S12 : Tentative d'accès aux secrets depuis une branche

```bash
git switch -c test-secrets
cat >> .github/workflows/pipeline.yml <<'YAML'

  tentative:
    runs-on: ubuntu-24.04
    environment: production
    permissions: {}
    steps:
      - run: echo "${{ secrets.VPS_SSH_KEY }}" | wc -c
YAML
git commit -am "S12 : tentative de lecture d'un secret de production"
git push -u origin test-secrets
```

- `git switch -c` crée une branche et s'y place.
- `cat >> fichier <<'YAML' ... YAML` ajoute ces lignes à la fin du fichier.

Ouvre ensuite une **pull request** depuis `test-secrets` vers `main` sur GitHub.

**Attendu** : le job `tentative` est refusé, car la branche n'est pas autorisée à utiliser l'environnement `production`. Les jobs « Données et modèle » et « Déploiement » ne s'exécutent pas sur une pull request.

**Capture 6.12** : le message de refus de l'environnement.

Puis ferme la pull request sans fusionner, et reviens sur `main` : `git switch main`.

## S7 : Retour arrière

1. Dans Actions, ouvre l'exécution de S2. Note le SHA complet du commit : clique sur le commit, puis copie l'identifiant de 40 caractères.
2. Choisis une version de modèle **précédente** dans MLflow, par exemple la version 1.
3. **Actions > retour-arriere > Run workflow**. Saisis le SHA et la version, puis lance.

**Attendu** : l'alias `champion` revient sur la version choisie, l'ancienne image est en service, et `/health` affiche l'ancien SHA.

**Capture 6.7** : le workflow `retour-arriere` au vert, et `/health`.

**À noter** : la durée entre `debut=` et `fin=`, affichés dans le résumé.

Remets ensuite la dernière version avec le même workflow (dernier SHA déployé et dernière version du modèle).

## S8 : Deux entraînements identiques

**Actions > pipeline-devsecmlops > Run workflow**, en cochant « Réentraîner ». Fais-le **deux fois** de suite.

**Attendu** : les deux nouvelles exécutions MLflow ont exactement les mêmes métriques.

**Capture 6.8** : dans MLflow, coche les deux exécutions puis clique sur **Compare**.

**Variante locale** (à noter aussi) : sur ton Mac, dans un dossier vide, refais `git clone` du dépôt, puis `dvc pull`, puis `dvc repro`. Les métriques dans `metrics.json` doivent être identiques.

## S11 : Dérive des données simulée

Sur ton **Mac**, envoie d'abord du trafic normal, puis lance l'analyse sur le **VPS** :

```bash
python scripts/simuler_trafic.py https://memoire-api.DOMAINE 500
ssh ubuntu@57.128.254.133 /opt/devsecmlops-poc/surveillance.sh
```

**Attendu** : `"alerte": false`.

Puis envoie du trafic dérivé et relance l'analyse :

```bash
python scripts/simuler_trafic.py https://memoire-api.DOMAINE 500 --derive
ssh ubuntu@57.128.254.133 /opt/devsecmlops-poc/surveillance.sh
```

**Attendu** : `ALERTE DE DÉRIVE`, avec la liste des variables dérivées (présence, devoirs, connexions, modalité, accès internet…). Le trafic simule l'arrivée d'une cohorte suivie à distance, avec un accès internet surtout mobile. **Aucun** pipeline ne démarre dans Actions : c'est le comportement voulu (procédure du tableau 4.4).

**Capture 6.11** : la sortie de la commande, et l'onglet Actions sans nouvelle exécution.

**Capture 5.15** : récupère le rapport HTML, puis ouvre-le dans le navigateur :

```bash
scp "ubuntu@57.128.254.133:/opt/devsecmlops-poc/surveillance/rapports/derive-*.html" .
```

---

## Carnet de mesures (à me renvoyer)

| Mesure | Valeur |
|---|---|
| Période des mesures (dates) | |
| Nombre d'exécutions du pipeline / dont réussies (hors échecs volontaires) | |
| S1 : heure du commit → heure de `fin=` | |
| S1 : interruption mesurée pendant le déploiement | |
| S2 : durée de l'exécution / délai commit des données → modèle en service | |
| S2 : F1 candidat / F1 champion | |
| S3 à S6, S9 : bloqué ? (oui/non) et étape qui bloque | |
| S7 : durée du retour arrière | |
| S8 : métriques des deux entraînements | |
| S10 : bloqué ? (doit être non) | |
| S11 : part des variables dérivées, normal / dérivé | |
| S12 : job refusé ? | |
| Disponibilité : nombre d'exécutions de `sonde-disponibilite` réussies / totales | |
| Étapes encore manuelles (lesquelles) | |
