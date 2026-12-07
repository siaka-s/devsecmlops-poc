#!/usr/bin/env bash
# Mesure l'interruption du service pendant un déploiement (tableau 6.2).
# Usage : bash scripts/mesurer_interruption.sh https://memoire-api.DOMAINE  (Ctrl+C pour arrêter)
# Interroge /health toutes les 0,5 s, compte les échecs et affiche un bilan à l'arrêt.
# Compatible avec le bash 3.2 livré avec macOS.
url="$1"
if [ -z "$url" ]; then echo "Adresse de l API manquante"; exit 1; fi
echecs=0; max=0; total=0; ko=0; debut=$(date +%T)
bilan() {
  echo
  echo "Bilan : $total requêtes de $debut à $(date +%T), $ko en échec."
  echo "Plus longue interruption : $max échec(s) consécutif(s), soit environ $((max / 2)) s."
  exit 0
}
trap bilan INT
while true; do
  total=$((total + 1))
  if curl -fsS --max-time 1 "$url/health" > /dev/null 2>&1; then
    [ "$echecs" -gt 0 ] && echo "$(date +%T) rétabli après ${echecs} échec(s), soit environ $((echecs / 2)) s"
    [ "$echecs" -gt "$max" ] && max=$echecs
    echecs=0
  else
    echecs=$((echecs + 1)); ko=$((ko + 1)); echo "$(date +%T) indisponible"
  fi
  sleep 0.5
done
