#!/usr/bin/env bash
# Installation du POC DevSecMLOps sur le VPS, en une seule fois (étape « Préparer le VPS » du guide).
# Lancement depuis le Mac :  ssh ubuntu@57.128.254.133 'bash -s' < installer-vps.sh
# Le script peut être relancé sans danger : il réutilise les mots de passe déjà créés.
# Il ne modifie aucun autre projet : il AJOUTE un fichier de site au Caddy partagé,
# le valide avant de recharger, et le retire si la validation échoue.
set -euo pipefail

DEPOT="https://github.com/siaka-s/devsecmlops-poc.git"
PROPRIETAIRE="siaka-s"
DOMAINE="57-128-254-133.sslip.io"
DOSSIER="/opt/devsecmlops-poc"
SITES="$HOME/Chips4Trees/infra/sites"
CADDY="infra-caddy-1"

etape() { echo; echo "==== $* ===="; }

etape "1/7 Vérifications"
docker network inspect edge >/dev/null || { echo "Réseau docker 'edge' introuvable"; exit 1; }
docker inspect "$CADDY" >/dev/null || { echo "Conteneur $CADDY introuvable"; exit 1; }
[ -d "$SITES" ] || { echo "Dossier $SITES introuvable"; exit 1; }
sudo -n true || { echo "sudo demande un mot de passe : relance avec  ssh -t ubuntu@57.128.254.133  puis colle le script"; exit 1; }
echo "OK : réseau edge, Caddy partagé et dossier des sites présents."

etape "2/7 Dossier du projet et fichiers de déploiement"
sudo mkdir -p "$DOSSIER/surveillance/rapports"
sudo chown -R "$USER:$USER" "$DOSSIER"
tmp=$(mktemp -d)
git clone --depth 1 -q "$DEPOT" "$tmp/depot"
cp "$tmp/depot/deploy/"{docker-compose.yml,deployer.sh,surveillance.sh,memoire.caddy} "$DOSSIER/"
chmod 755 "$DOSSIER/deployer.sh" "$DOSSIER/surveillance.sh"
rm -rf "$tmp"
cd "$DOSSIER"
echo "Fichiers copiés dans $DOSSIER."

etape "3/7 Fichier secret .env"
if [ ! -f .env ]; then
  umask 077
  cat > .env <<EOF
GH_PROPRIETAIRE=$PROPRIETAIRE
IMAGE_TAG=premier
MINIO_ROOT_USER=memoire-admin
MINIO_ROOT_PASSWORD=$(openssl rand -hex 24)
MLFLOW_MOT_DE_PASSE=$(openssl rand -hex 18)
EOF
  echo ".env créé (droits 600)."
else
  grep -q '^MLFLOW_MOT_DE_PASSE=' .env || echo "MLFLOW_MOT_DE_PASSE=$(openssl rand -hex 18)" >> .env
  echo ".env existant conservé."
fi
chmod 600 .env
set -a; . ./.env; set +a

etape "4/7 Démarrage de MLflow et MinIO"
# Le volume de MinIO doit appartenir à l'utilisateur non root de l'image (65532).
docker volume create devsecmlops-poc_minio >/dev/null
docker run --rm -v devsecmlops-poc_minio:/data busybox:1.37 chown -R 65532:65532 /data
docker compose up -d memoire-mlflow memoire-minio
sleep 8
docker compose ps

etape "5/7 Bucket 'dvc' dans MinIO"
MC_HOST="http://$MINIO_ROOT_USER:$MINIO_ROOT_PASSWORD@memoire-minio:9000"
docker run --rm --network edge -e MC_HOST_local="$MC_HOST" cgr.dev/chainguard/minio-client:latest mb --ignore-existing local/dvc
docker run --rm --network edge -e MC_HOST_local="$MC_HOST" cgr.dev/chainguard/minio-client:latest ls local

etape "6/7 Sous-domaines sur le Caddy partagé"
empreinte=$(docker exec "$CADDY" caddy hash-password --plaintext "$MLFLOW_MOT_DE_PASSE")
sed -e "s/DOMAINE/$DOMAINE/g" -e "s|HASH_MOT_DE_PASSE|$empreinte|" memoire.caddy > "$SITES/memoire.caddy"
if ! docker exec "$CADDY" caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile >/tmp/validation-caddy.txt 2>&1; then
  if grep -q "basic_auth" /tmp/validation-caddy.txt; then
    sed -i 's/basic_auth/basicauth/' "$SITES/memoire.caddy"
  fi
  if ! docker exec "$CADDY" caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile >/tmp/validation-caddy.txt 2>&1; then
    rm -f "$SITES/memoire.caddy"
    echo "Validation Caddy en échec : fichier retiré, aucun site touché. Détail :"
    tail -5 /tmp/validation-caddy.txt
    exit 1
  fi
fi
docker exec "$CADDY" caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile
echo "Caddy rechargé sans coupure."

etape "7/7 Clé SSH réservée au pipeline"
if ! grep -q "github-actions-memoire" ~/.ssh/authorized_keys; then
  ssh-keygen -q -t ed25519 -N "" -C "github-actions-memoire" -f /tmp/gh-memoire
  echo "command=\"$DOSSIER/deployer.sh\",restrict $(cat /tmp/gh-memoire.pub)" >> ~/.ssh/authorized_keys
  CLE_PRIVEE=$(cat /tmp/gh-memoire)
  rm -f /tmp/gh-memoire /tmp/gh-memoire.pub
else
  CLE_PRIVEE="(déjà créée lors d'un passage précédent : réutilise celle copiée dans GitHub)"
fi
sleep 5
echo "Test MLflow (401 attendu) : $(curl -s -o /dev/null -w '%{http_code}' https://memoire-mlflow.$DOMAINE/)"
echo "Test Chips4Trees (doit rester normal) : $(curl -s -o /dev/null -w '%{http_code}' https://chips4trees.com/)"

cat <<EOF

################################################################
  VALEURS À COLLER DANS GITHUB (Settings > Environments)
  Ne les partage avec personne d'autre.
################################################################
[entrainement] MLFLOW_TRACKING_PASSWORD = $MLFLOW_MOT_DE_PASSE
[entrainement] DVC_SECRET_ACCESS_KEY    = $MINIO_ROOT_PASSWORD

[production]   VPS_KNOWN_HOSTS (une ligne) :
$(ssh-keyscan -t ed25519 localhost 2>/dev/null | sed 's/^localhost/57.128.254.133/')

[production]   VPS_SSH_KEY (tout le bloc, lignes BEGIN et END comprises) :
$CLE_PRIVEE
################################################################
EOF
