#!/usr/bin/env bash
# Seule commande autorisée pour la clé SSH du pipeline (option command= dans authorized_keys).
# Le pipeline envoie « deployer <sha> » : on vérifie strictement le format avant toute action.
set -euo pipefail

demande="${SSH_ORIGINAL_COMMAND:-${*:-}}"
if [[ ! "$demande" =~ ^deployer\ ([0-9a-f]{40})$ ]]; then
  echo "Commande refusée : $demande" >&2
  exit 1
fi
tag="${BASH_REMATCH[1]}"
cd /opt/devsecmlops-poc

precedent=$(grep '^IMAGE_TAG=' .env | cut -d= -f2)
sed -i "s/^IMAGE_TAG=.*/IMAGE_TAG=${tag}/" .env

docker compose pull memoire-api
docker compose up -d --no-deps memoire-api

echo "$(date -u +%FT%TZ) ${precedent} -> ${tag}" >> historique-deploiements.log
echo "Image ${tag} en service (précédente : ${precedent})."
