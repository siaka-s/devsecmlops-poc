"""Étape 1 du pipeline DVC : valider les données. Code de sortie 1 = lot refusé."""
import json
import sys
from pathlib import Path

import pandera as pa

from ml.donnees import charger
from ml.schema import SCHEMA_APPRENANTES

FICHIERS = ["data/apprenantes.csv", "data/test_fige.csv"]


def main() -> int:
    rapport = {}
    ok = True
    for f in FICHIERS:
        try:
            df = charger(f)
            SCHEMA_APPRENANTES.validate(df, lazy=True)   # lazy : liste toutes les erreurs d'un coup
            rapport[f] = {"statut": "conforme", "lignes": len(df)}
            print(f"[OK] {f} : {len(df)} lignes conformes")
        except pa.errors.SchemaErrors as e:
            ok = False
            erreurs = e.failure_cases[["column", "check", "failure_case"]].head(20)
            rapport[f] = {"statut": "refusé", "erreurs": erreurs.astype(str).to_dict("records")}
            print(f"[REFUS] {f} : {len(e.failure_cases)} erreur(s) de validation")
            print(erreurs.to_string(index=False))
        except Exception as e:  # colonne manquante au chargement, fichier illisible...
            ok = False
            rapport[f] = {"statut": "refusé", "erreurs": [str(e)]}
            print(f"[REFUS] {f} : {e}")
    Path("rapports").mkdir(exist_ok=True)
    Path("rapports/validation.json").write_text(json.dumps(rapport, indent=2, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
