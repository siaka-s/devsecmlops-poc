#!/usr/bin/env bash
# Mesure l'interruption du service pendant un déploiement (tableau 6.2).
# Usage : bash scripts/mesurer_interruption.sh https://memoire-api.DOMAINE  (Ctrl+C pour arrêter)
# Interroge /health toutes les 0,5 s et compte les échecs consécutifs.
url="${1:?URL de l'API manquante}"
echecs=0; max=0
while true; do
  if curl -fsS --max-time 1 "$url/health" > /dev/null 2>&1; then
    [ "$echecs" -gt 0 ] && echo "$(date +%T) rétabli après ${echecs} échec(s), soit environ $((echecs / 2)) s"
    [ "$echecs" -gt "$max" ] && max=$echecs
    echecs=0
  else
    echecs=$((echecs + 1)); echo "$(date +%T) indisponible"
  fi
  sleep 0.5
done
