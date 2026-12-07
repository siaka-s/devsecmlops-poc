"""Envoie des requêtes réalistes à l'API, à partir du jeu de test figé.

Usage : python scripts/simuler_trafic.py <url_api> <nombre> [--derive]
  --derive : simule une nouvelle cohorte très différente (scénario S11) : ouverture d'un parcours
             à distance, accès internet surtout mobile, assiduité et activité en ligne plus faibles.
"""
import json
import random
import sys
import urllib.request

import pandas as pd


def main(url: str, n: int, derive: bool) -> None:
    df = pd.read_csv("data/test_fige.csv")
    rng = random.Random(7)
    ok = 0
    for _ in range(n):
        a = df.iloc[rng.randrange(len(df))].drop(["id_apprenante", "abandon"]).to_dict()
        for c in ["temps_trajet_min", "absences_consecutives_max", "retards_s4"]:
            a[c] = int(a[c])
        if derive:
            a["modalite"] = "À distance"
            a["temps_trajet_min"] = 0
            a["acces_internet"] = "Mobile" if rng.random() < 0.8 else "Aucun"
            a["taux_presence_s4"] = round(max(0.0, a["taux_presence_s4"] - 0.25), 2)
            a["devoirs_rendus_s4"] = round(max(0.0, a["devoirs_rendus_s4"] - 0.2), 2)
            a["connexions_lms_semaine"] = round(a["connexions_lms_semaine"] * 0.5, 1)
        req = urllib.request.Request(f"{url}/predict", data=json.dumps(a).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as r:
            ok += r.status == 200
    print(f"{ok}/{n} requêtes acceptées ({'cohorte dérivée' if derive else 'cohorte habituelle'})")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1].rstrip("/"), int(sys.argv[2]), "--derive" in sys.argv)
