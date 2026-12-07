"""Rapport de dérive : compare les apprenantes évaluées en production aux données d'entraînement.

Usage : python monitoring/derive.py <reference.csv> <predictions.jsonl> <dossier_sortie>

Une alerte est un DÉCLENCHEUR, pas un diagnostic : ce script ne lance jamais
de réentraînement. Il écrit un rapport HTML, un résumé JSON, et sort avec le code 2 en cas d'alerte.
"""
import json
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from evidently.metric_preset import DataDriftPreset
from evidently.report import Report

# Variables constantes dans un échantillon dérivé : avertissements numériques sans conséquence.
warnings.filterwarnings("ignore", category=RuntimeWarning)

VARIABLES = ["taux_presence_s4", "absences_consecutives_max", "retards_s4", "devoirs_rendus_s4",
             "connexions_lms_semaine", "note_moyenne_quiz", "temps_trajet_min",
             "modalite", "acces_internet", "ordinateur_personnel", "situation"]
# Seuils fixés pour un échantillon de 500 requêtes (le test statistique dépend de la taille).
TAILLE_ECHANTILLON = 500
PART_VARIABLES_DERIVEES_MAX = 0.3


def main(reference: str, journal: str, sortie: str) -> int:
    ref = pd.read_csv(reference)
    lignes = [json.loads(l) for l in Path(journal).read_text().splitlines() if l.strip()]
    prod = pd.DataFrame(lignes).tail(TAILLE_ECHANTILLON)
    if len(prod) < TAILLE_ECHANTILLON:
        print(f"Échantillon insuffisant : {len(prod)} requêtes (minimum {TAILLE_ECHANTILLON}). Pas de conclusion.")
        return 0

    rapport = Report(metrics=[DataDriftPreset()])
    rapport.run(reference_data=ref[VARIABLES], current_data=prod[VARIABLES])

    horodatage = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    Path(sortie).mkdir(parents=True, exist_ok=True)
    rapport.save_html(f"{sortie}/derive-{horodatage}.html")

    resultat = rapport.as_dict()["metrics"][0]["result"]
    part = resultat["share_of_drifted_columns"]
    derivees = [c for c, d in rapport.as_dict()["metrics"][1]["result"]["drift_by_columns"].items() if d["drift_detected"]]
    resume = {"horodatage": horodatage, "requetes_analysees": len(prod), "part_variables_derivees": round(part, 3),
              "variables_derivees": derivees, "alerte": part > PART_VARIABLES_DERIVEES_MAX}
    Path(f"{sortie}/derive-{horodatage}.json").write_text(json.dumps(resume, indent=2, ensure_ascii=False))
    print(json.dumps(resume, indent=2, ensure_ascii=False))
    if resume["alerte"]:
        print("ALERTE DE DÉRIVE : ouvrir la procédure d'investigation (tableau 4.4). Aucun réentraînement automatique.")
        return 2
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
