"""Fabrique les versions de données utilisées par les scénarios du chapitre 6.

Usage : python scripts/fabriquer_donnees.py <version>
  init           : crée data/test_fige.csv (20 %, jamais modifié ensuite) et data/apprenantes.csv = v1
  v1             : cohortes anciennes, 60 % des apprenantes (situation de départ)
  v2             : toutes les cohortes, dont la nouvelle (nouvelle version des données, S2)
  corrompue      : v2 avec une colonne supprimée et des valeurs invalides (S5)
  degradee       : v2 avec 45 % des abandons mal enregistrés -> modèle sous le seuil absolu (S6)
  baisse-legere  : v2 dont une partie des abandons n'a pas été saisie -> au-dessus du seuil mais
                   moins bon que le champion (S9)
Les données sont SYNTHÉTIQUES (scripts/generer_cohortes.py) : aucune donnée réelle d'apprenante.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # pour importer ml/ et scripts/
from scripts.generer_cohortes import generer  # noqa: E402

GRAINE = 42


def main(version: str) -> None:
    brut = generer()
    test = brut.groupby("abandon", group_keys=False).sample(frac=0.2, random_state=GRAINE)
    reste = brut.drop(test.index).reset_index(drop=True)   # ordre = ordre d'inscription (cohortes)
    Path("data").mkdir(exist_ok=True)

    if version == "init":
        test.to_csv("data/test_fige.csv", index=False)
        version = "v1"

    if version == "v1":
        df = reste.iloc[: int(len(reste) * 0.6)]
    elif version == "v2":
        df = reste
    elif version == "corrompue":
        df = reste.drop(columns=["devoirs_rendus_s4"]).copy()
        df.loc[df.index[:25], "taux_presence_s4"] = 1.4       # présence de 140 % : impossible
        df.loc[df.index[25:50], "centre"] = "Centre inconnu"  # valeur hors référentiel
    elif version == "degradee":
        df = reste.copy()
        rng = np.random.default_rng(GRAINE)
        masque = rng.random(len(df)) < 0.45
        df.loc[masque, "abandon"] = df.loc[masque, "abandon"].map({"Oui": "Non", "Non": "Oui"})
    elif version == "baisse-legere":
        df = reste.copy()
        rng = np.random.default_rng(GRAINE)
        masque = (df["abandon"] == "Oui") & (rng.random(len(df)) < TAUX_NON_SAISIS)
        df.loc[masque, "abandon"] = "Non"
    else:
        sys.exit(f"Version inconnue : {version}")

    df.to_csv("data/apprenantes.csv", index=False)
    print(f"data/apprenantes.csv <- version '{version}' ({len(df)} lignes)")


TAUX_NON_SAISIS = 0.12

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
