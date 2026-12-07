#!/usr/bin/env bash
# Lancé par cron chaque jour : rapport de dérive Evidently sur les 500 dernières requêtes.
set -euo pipefail
cd /opt/devsecmlops-poc
docker run --rm --network none \
  -v devsecmlops-poc_journal:/journal:ro \
  -v "$PWD/surveillance/reference.csv:/ref/reference.csv:ro" \
  -v "$PWD/surveillance/rapports:/rapports" \
  memoire-surveillance:local /ref/reference.csv /journal/predictions.jsonl /rapports \
  || echo "$(date -u +%FT%TZ) ALERTE DE DÉRIVE : voir surveillance/rapports" >> surveillance/alertes.log
