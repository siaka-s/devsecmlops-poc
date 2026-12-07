# Guide de mise en œuvre du POC DevSecMLOps

Ce guide installe le POC du mémoire **à côté** des projets déjà en production sur le VPS (Chips4Trees, Akwaba Bébé), sans les toucher. Chaque commande est expliquée.

Durée estimée : 4 à 6 heures pour l'installation, puis 6 à 8 heures pour les scénarios (voir `SCENARIOS.md`).

> **Règle d'or** : ne colle jamais un mot de passe, une clé privée ou un jeton dans une discussion (avec Claude ou quelqu'un d'autre). Quand une étape échoue, colle seulement le message d'erreur.

---

## Étape 0 : Deux choix à faire avant de commencer

1. **Ton identifiant GitHub**, en minuscules. Dans ce guide : `UTILISATEUR`.
2. **Le domaine du POC**. Dans ce guide : `DOMAINE`. Le POC crée trois sous-domaines : `memoire-api.DOMAINE`, `memoire-mlflow.DOMAINE` et `memoire-s3.DOMAINE`. Utilise un domaine que tu contrôles. Si tu utilises `chips4trees.com`, demande d'abord l'accord du client, car c'est son domaine.

Dans tout le guide, remplace `UTILISATEUR` et `DOMAINE` par tes valeurs.

---

## Étape 1 : Préparer ton ordinateur (Mac)

### 1.1 Installer uv (gestionnaire Python)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

- `curl` télécharge le script d'installation officiel de uv.
- `-L` suit les redirections, `-s` masque la barre de progression, `-S` affiche quand même les erreurs, `-f` échoue proprement si le serveur renvoie une erreur.
- `| sh` exécute le script téléchargé.

Ferme puis rouvre le terminal pour que la commande `uv` soit reconnue.

### 1.2 Décompresser le dépôt et créer l'environnement Python

```bash
cd ~/Documents
unzip devsecmlops-poc.zip
cd devsecmlops-poc
uv venv -p 3.12 .venv
source .venv/bin/activate
uv pip install --require-hashes -r requirements-ml.txt
```

- `unzip` extrait le dossier du POC.
- `uv venv -p 3.12 .venv` crée un environnement Python 3.12 isolé dans le dossier `.venv`. uv télécharge Python 3.12 s'il manque.
- `source .venv/bin/activate` active cet environnement : les commandes `python`, `dvc` et `pytest` utilisent désormais ses versions.
- `uv pip install --require-hashes -r requirements-ml.txt` installe les versions **exactes** du fichier verrouillé. `--require-hashes` vérifie l'empreinte de chaque paquet : un paquet modifié serait refusé.

### 1.3 Vérifier que tout fonctionne en local

```bash
python scripts/fabriquer_donnees.py init
python -m ml.valider && python -m ml.entrainer && python -m ml.evaluer
pytest -q
```

- `fabriquer_donnees.py init` génère des données **synthétiques** d'apprenantes (8 000 profils fictifs). Elles reproduisent la structure des feuilles de présence et de l'activité sur Moodle, sans aucune donnée réelle. La commande crée `data/test_fige.csv` (20 % des profils, qui ne changeront plus jamais) et `data/apprenantes.csv` (version 1 des données).
- Les trois commandes `python -m ml.…` valident les données, entraînent le modèle puis l'évaluent.
- `pytest -q` lance tous les tests. `-q` signifie « affichage court ».

**Résultat attendu** : `F1 ≈ 0.6711` et `8 passed, 1 skipped`. Le test sauté est la comparaison au modèle en service : il n'y a pas encore de modèle en service.

La génération est reproductible : la même commande produit toujours exactement les mêmes données.

---

## Étape 2 : Créer les trois sous-domaines chez LWS

Dans la zone DNS de `DOMAINE`, ajoute trois enregistrements **A** pointant vers `57.128.254.133` :

| Nom | Type | Valeur |
|---|---|---|
| `memoire-api` | A | 57.128.254.133 |
| `memoire-mlflow` | A | 57.128.254.133 |
| `memoire-s3` | A | 57.128.254.133 |

Vérifie la propagation depuis ton Mac :

```bash
dig +short memoire-api.DOMAINE
```

- `dig` interroge le DNS. `+short` n'affiche que la réponse.
- Tu dois voir `57.128.254.133`. La propagation prend de quelques minutes à une heure. Passe à l'étape 3 en attendant.

---

## Étape 3 : Préparer le VPS

Connecte-toi : `ssh ubuntu@57.128.254.133`.

### 3.1 Créer le dossier du projet

```bash
sudo mkdir -p /opt/devsecmlops-poc/surveillance/rapports
sudo chown -R ubuntu:ubuntu /opt/devsecmlops-poc
cd /opt/devsecmlops-poc
```

- `mkdir -p` crée le dossier et ses parents. `-p` évite une erreur s'ils existent déjà.
- `chown -R ubuntu:ubuntu` donne le dossier à ton utilisateur. `-R` s'applique à tout le contenu.
- Le dossier est dans `/opt`, comme Akwaba Bébé. Les dossiers des autres projets ne sont pas touchés.

### 3.2 Copier les fichiers de déploiement depuis ton Mac

Sur **ton Mac**, dans le dossier du POC :

```bash
scp deploy/docker-compose.yml deploy/deployer.sh deploy/surveillance.sh deploy/.env.example deploy/memoire.caddy ubuntu@57.128.254.133:/opt/devsecmlops-poc/
```

- `scp` copie des fichiers par SSH. La destination s'écrit `utilisateur@serveur:dossier`.

### 3.3 Créer le fichier de configuration secret

Sur le **VPS** :

```bash
cd /opt/devsecmlops-poc
cp .env.example .env
chmod 600 .env
openssl rand -base64 32
nano .env
```

- `cp` crée `.env` à partir du modèle.
- `chmod 600 .env` : seul ton utilisateur peut lire et écrire ce fichier. Il contiendra des mots de passe.
- `openssl rand -base64 32` génère un mot de passe aléatoire de 32 octets. Copie-le pour `MINIO_ROOT_PASSWORD`.
- `nano .env` ouvre l'éditeur. Remplis `GH_PROPRIETAIRE=UTILISATEUR` et `MINIO_ROOT_PASSWORD=...`. Laisse `IMAGE_TAG=premier`. Enregistre avec `Ctrl+O`, `Entrée`, puis quitte avec `Ctrl+X`.

Note ce mot de passe MinIO dans ton gestionnaire de mots de passe : il servira aussi dans GitHub.

### 3.4 Démarrer MLflow et le stockage des données (MinIO)

```bash
docker compose up -d memoire-mlflow memoire-minio
docker compose ps
```

- `docker compose up -d` démarre les services nommés en arrière-plan (`-d` = détaché). On ne démarre **pas** encore `memoire-api` : son image n'existe pas tant que le pipeline n'a pas tourné une première fois.
- `docker compose ps` affiche l'état des conteneurs. Les deux doivent être `Up`.

### 3.5 Créer l'espace de stockage des données (« bucket »)

```bash
source .env
docker run --rm --network edge --entrypoint sh minio/mc:RELEASE.2025-04-16T18-13-26Z -c "mc alias set local http://memoire-minio:9000 $MINIO_ROOT_USER $MINIO_ROOT_PASSWORD && mc mb --ignore-existing local/dvc && mc ls local"
```

- `source .env` charge les variables du fichier dans le terminal, sans les afficher.
- `docker run --rm` lance un conteneur temporaire, supprimé à la fin (`--rm`).
- `--network edge` le place sur le réseau `edge` pour qu'il joigne `memoire-minio` par son nom.
- `mc` est le client MinIO : `alias set` enregistre la connexion, `mc mb` crée le bucket `dvc` (`--ignore-existing` évite une erreur s'il existe déjà), `mc ls` liste les buckets pour vérifier.

**Résultat attendu** : une ligne contenant `dvc/`.

### 3.6 Brancher les sous-domaines sur le Caddy partagé

Génère l'empreinte du mot de passe qui protégera l'interface MLflow :

```bash
openssl rand -base64 24
docker exec -it infra-caddy-1 caddy hash-password
```

- La première commande génère un mot de passe pour MLflow. Note-le : c'est `MLFLOW_TRACKING_PASSWORD`.
- `docker exec -it infra-caddy-1 caddy hash-password` demande à Caddy de transformer ce mot de passe en empreinte. Colle le mot de passe quand il le demande (deux fois). Caddy ne stocke que l'empreinte, jamais le mot de passe.

Prépare ensuite le fichier du site :

```bash
nano memoire.caddy
```

- Remplace les trois `DOMAINE` et `HASH_MOT_DE_PASSE` par l'empreinte (elle commence par `$2a$`).

Avant de l'installer, vérifie comment le Caddy existant charge ses fichiers :

```bash
ls ~/Chips4Trees/infra/sites/
docker exec infra-caddy-1 sh -c 'ls /etc/caddy; grep -n import /etc/caddy/Caddyfile'
```

- La première ligne liste les fichiers de sites existants.
- La seconde montre la ligne `import` du Caddyfile, qui charge les fichiers du dossier `sites`.

Installe le fichier, puis **valide avant de recharger** :

```bash
cp memoire.caddy ~/Chips4Trees/infra/sites/memoire.caddy
docker exec infra-caddy-1 caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
docker exec infra-caddy-1 caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile
```

- `caddy validate` vérifie la configuration **sans l'appliquer**. Si elle affiche une erreur, ne recharge pas : supprime `~/Chips4Trees/infra/sites/memoire.caddy` et envoie-moi l'erreur.
- `caddy reload` applique la nouvelle configuration **sans couper** les sites existants.
- Si le Caddyfile n'est pas dans `/etc/caddy/` (selon la sortie de `ls`), adapte le chemin.
- Si la validation signale une directive `basic_auth` inconnue, la version de Caddy est ancienne : remplace `basic_auth` par `basicauth`.

Vérifie depuis ton Mac, une fois le DNS propagé :

```bash
curl -I https://memoire-mlflow.DOMAINE
curl -I https://chips4trees.com
```

- `curl -I` n'affiche que les en-têtes de la réponse.
- MLflow doit répondre `401` : il demande le mot de passe, la protection fonctionne.
- Chips4Trees doit toujours répondre normalement : rien n'a été cassé.

### 3.7 Créer la clé SSH réservée au pipeline

Sur **ton Mac** :

```bash
ssh-keygen -t ed25519 -C "github-actions-memoire" -f ~/.ssh/github-actions-memoire -N ""
cat ~/.ssh/github-actions-memoire.pub
```

- `ssh-keygen` crée une paire de clés : `-t ed25519` choisit l'algorithme, `-C` ajoute un commentaire, `-f` choisit le nom du fichier, `-N ""` ne met pas de phrase de passe (GitHub Actions ne peut pas en saisir une).
- `cat` affiche la clé **publique**, qu'on peut partager sans risque.

Sur le **VPS**, ajoute cette clé avec une restriction forte :

```bash
nano ~/.ssh/authorized_keys
```

Ajoute **une seule ligne**, à la fin du fichier :

```
command="/opt/devsecmlops-poc/deployer.sh",restrict ssh-ed25519 AAAA...ta-clé... github-actions-memoire
```

- `command="..."` : quelle que soit la commande demandée, cette clé ne peut lancer **que** `deployer.sh`. Ce script refuse tout ce qui n'est pas « deployer + SHA de 40 caractères ». C'est le moindre privilège.
- `restrict` interdit le reste : pas de terminal interactif, pas de redirection de ports.

Teste depuis ton Mac :

```bash
ssh -i ~/.ssh/github-actions-memoire ubuntu@57.128.254.133 "ls /"
```

- `-i` choisit la clé à utiliser.

**Résultat attendu** : `Commande refusée : ls /`. La clé ne peut rien faire d'autre que déployer.

Récupère aussi l'empreinte du serveur, qui servira au pipeline :

```bash
ssh-keyscan -t ed25519 57.128.254.133
```

- `ssh-keyscan` affiche la clé publique du serveur. Le pipeline la compare à chaque connexion, ce qui l'empêche de parler à un faux serveur.

---

## Étape 4 : Créer le dépôt GitHub

### 4.1 Créer le dépôt et pousser le code

Sur github.com, crée un dépôt **public** nommé `devsecmlops-poc`, sans README. Un dépôt public évite de configurer un accès au registre d'images sur le VPS. Il ne contient aucun secret : Gitleaks le garantit.

Sur ton Mac, dans le dossier du POC :

```bash
git init -b main
dvc init
git add -A
git commit -m "Initialisation du POC DevSecMLOps"
git remote add origin git@github.com:UTILISATEUR/devsecmlops-poc.git
git push -u origin main
```

- `git init -b main` crée le dépôt local avec la branche `main`.
- `dvc init` prépare DVC (dossier `.dvc/`).
- `git add -A` puis `git commit` enregistrent tous les fichiers. Les données sont exclues par `.gitignore`.
- `git remote add origin ...` déclare le dépôt GitHub, et `git push -u origin main` l'envoie.

Ce premier envoi lance le pipeline. Les étapes « Données et modèle » échoueront, car les secrets ne sont pas encore configurés : c'est normal.

### 4.2 Créer les deux environnements protégés

Dans le dépôt : **Settings > Environments > New environment**.

**Environnement `entrainement`**
- Deployment branches and tags : **Selected branches**, puis ajoute `main`.
- Environment secrets :

| Secret | Valeur |
|---|---|
| `MLFLOW_TRACKING_URI` | `https://memoire-mlflow.DOMAINE` |
| `MLFLOW_TRACKING_USERNAME` | `mlflow` |
| `MLFLOW_TRACKING_PASSWORD` | le mot de passe MLflow (étape 3.6) |
| `DVC_ACCESS_KEY_ID` | la valeur de `MINIO_ROOT_USER` |
| `DVC_SECRET_ACCESS_KEY` | la valeur de `MINIO_ROOT_PASSWORD` |

**Environnement `production`**
- Deployment branches and tags : **Selected branches**, puis ajoute `main`.
- Environment secrets :

| Secret | Valeur |
|---|---|
| `VPS_HOST` | `57.128.254.133` |
| `VPS_USER` | `ubuntu` |
| `VPS_SSH_KEY` | le contenu de `~/.ssh/github-actions-memoire` (clé **privée**, à copier avec `pbcopy < ~/.ssh/github-actions-memoire`) |
| `VPS_KNOWN_HOSTS` | la ligne affichée par `ssh-keyscan` |

- Environment variables : `API_URL` = `https://memoire-api.DOMAINE`.

Pour une PME, on utiliserait plutôt des comptes MinIO à droits limités au lieu du compte administrateur. Je le mentionnerai dans les limites du mémoire.

### 4.3 Configurer le stockage DVC

Sur ton Mac :

```bash
dvc remote add -d stockage s3://dvc
dvc remote modify stockage endpointurl https://memoire-s3.DOMAINE
export AWS_ACCESS_KEY_ID=memoire-admin
export AWS_SECRET_ACCESS_KEY='le-mot-de-passe-minio'
```

- `dvc remote add -d` déclare l'espace de stockage `s3://dvc` (`-d` = stockage par défaut).
- `dvc remote modify ... endpointurl` indique l'adresse de MinIO. L'adresse n'est pas secrète, elle est versionnée.
- Les deux `export` donnent les identifiants à DVC **pour cette session du terminal uniquement**. Ils ne sont jamais écrits dans le dépôt.

### 4.4 Versionner la première version des données

```bash
python scripts/fabriquer_donnees.py init
dvc add data/apprenantes.csv data/test_fige.csv
dvc push
git add data/*.dvc data/.gitignore .dvc/config
git commit -m "Données : version 1"
git push
```

- `dvc add` calcule l'empreinte de chaque fichier et crée un petit fichier `.dvc` qui la contient. C'est ce petit fichier qui est versionné dans Git.
- `dvc push` envoie les données réelles vers MinIO.
- Le commit du fichier `.dvc` est ce qui **déclenche** l'entraînement dans le pipeline.

**Résultat attendu** dans l'onglet **Actions** : les étapes 1, 2 et 3 réussissent (version 1 du modèle promue « champion »). L'étape 4 (déploiement) échoue, parce que l'image est encore privée. C'est l'étape suivante.

### 4.5 Rendre l'image publique et terminer le premier déploiement

Sur GitHub : ton profil > **Packages** > `devsecmlops-poc` > **Package settings** > **Change visibility** > **Public**.

Puis, dans l'exécution du pipeline qui a échoué : **Re-run failed jobs**.

**Résultat attendu** : l'étape 4 réussit, et `https://memoire-api.DOMAINE/docs` affiche la documentation de l'API.

---

## Étape 5 : Installer la surveillance de la dérive

Sur le **VPS** :

```bash
cd /opt/devsecmlops-poc
git clone https://github.com/UTILISATEUR/devsecmlops-poc.git src
docker build -f src/monitoring/Dockerfile -t memoire-surveillance:local src
sudo chown -R 10001 surveillance/rapports
```

- `git clone` récupère le code public du dépôt dans `src`.
- `docker build -f ... -t ...` construit l'image de surveillance : `-f` indique le Dockerfile, `-t` donne un nom à l'image.
- `chown -R 10001` donne le dossier des rapports à l'utilisateur sans privilèges du conteneur.

Depuis ton **Mac**, envoie les données de référence (les données d'entraînement du champion) :

```bash
scp data/apprenantes.csv ubuntu@57.128.254.133:/opt/devsecmlops-poc/surveillance/reference.csv
```

Sur le **VPS**, programme un rapport quotidien :

```bash
crontab -e
```

Ajoute la ligne : `0 6 * * * /opt/devsecmlops-poc/surveillance.sh`

- `crontab -e` ouvre la liste des tâches planifiées de ton utilisateur.
- `0 6 * * *` signifie « tous les jours à 6 h 00 ». Pendant les scénarios, on lance le script à la main.

---

## Que faire si une étape échoue ?

Copie le message d'erreur (jamais de secret) et colle-le dans notre discussion. Les erreurs les plus probables :

| Symptôme | Cause probable |
|---|---|
| `dvc push` : erreur d'accès | `AWS_ACCESS_KEY_ID` ou `AWS_SECRET_ACCESS_KEY` mal exportés, ou DNS pas encore propagé |
| Étape 2 : `401` sur MLflow | Mauvais `MLFLOW_TRACKING_PASSWORD`, ou empreinte mal copiée dans `memoire.caddy` |
| Étape 4 : `Permission denied (publickey)` | Clé privée mal collée dans `VPS_SSH_KEY` (elle doit inclure les lignes `BEGIN` et `END`) |
| Étape 4 : `pull access denied` | Image encore privée (étape 4.5) |
| Certificat HTTPS absent | DNS pas encore propagé : Caddy réessaie tout seul |
