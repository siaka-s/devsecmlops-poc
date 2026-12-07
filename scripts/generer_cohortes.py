"""Génère des données SYNTHÉTIQUES d'apprenantes, calquées sur la structure des fichiers de suivi
d'un programme de formation numérique (feuilles de présence + activité sur la plateforme Moodle).

Aucune donnée réelle : chaque ligne est tirée au hasard selon des relations plausibles
(ex. : un long trajet et l'absence d'ordinateur réduisent l'assiduité, qui augmente le risque d'abandon).
La graine fixe rend la génération reproductible.

Usage (appelé par fabriquer_donnees.py) : generer(n, graine) -> DataFrame
"""
import numpy as np
import pandas as pd

from ml.referentiels import AGES, CENTRES, INTERNET, MODALITES, NIVEAUX, PROGRAMMES, SITUATIONS


def _sigmoide(x):
    return 1 / (1 + np.exp(-x))


def generer(n: int = 8000, graine: int = 2026) -> pd.DataFrame:
    rng = np.random.default_rng(graine)
    centre = rng.choice(CENTRES, n, p=[0.28, 0.22, 0.16, 0.12, 0.11, 0.11])
    programme = rng.choice(PROGRAMMES, n, p=[0.28, 0.18, 0.16, 0.2, 0.18])
    modalite = rng.choice(MODALITES, n, p=[0.55, 0.3, 0.15])
    age = rng.choice(AGES, n, p=[0.38, 0.37, 0.18, 0.07])
    niveau = rng.choice(NIVEAUX, n, p=[0.12, 0.33, 0.3, 0.25])
    situation = rng.choice(SITUATIONS, n, p=[0.32, 0.33, 0.22, 0.13])
    ordinateur = rng.choice(["Oui", "Non"], n, p=[0.62, 0.38])
    internet = rng.choice(INTERNET, n, p=[0.3, 0.6, 0.1])

    trajet = np.where(modalite == "À distance", 0,
                      np.clip(rng.gamma(2.2, 18, n) + np.isin(centre, ["Abidjan-Yopougon"]) * 15, 5, 180)).round().astype(int)

    # Engagement latent : non observé, il guide toutes les variables d'assiduité.
    engagement = (0.8 + rng.normal(0, 1, n)
                  - 0.012 * trajet
                  - 0.45 * (ordinateur == "Non")
                  - 0.5 * (internet == "Aucun") - 0.15 * (internet == "Mobile")
                  - 0.35 * (situation == "En emploi") - 0.2 * (situation == "Entrepreneure")
                  + 0.15 * (niveau == "BAC+3 et plus") - 0.25 * (niveau == "BEPC")
                  - 0.25 * (modalite == "À distance"))

    presence = np.clip(_sigmoide(1.7 + 1.1 * engagement + rng.normal(0, 0.6, n)), 0, 1).round(2)
    absences_consec = np.clip(rng.poisson(np.exp(0.4 - 0.9 * engagement)), 0, 12)
    retards = np.clip(rng.poisson(np.exp(0.6 + 0.004 * trajet - 0.4 * engagement)), 0, 20)
    devoirs = np.clip(_sigmoide(0.9 + 1.0 * engagement + 0.4 * (ordinateur == "Oui") + rng.normal(0, 0.7, n)), 0, 1).round(2)
    connexions = np.clip(rng.gamma(2.0, np.exp(1.1 + 0.45 * engagement + 0.3 * (internet == "Fixe")), n), 0, 40).round(1)
    quiz = np.clip(11 + 2.2 * engagement + 0.8 * (niveau == "BAC+3 et plus") + rng.normal(0, 2.5, n), 0, 20).round(1)

    # Risque d'abandon : dépend surtout de l'assiduité observée, plus une part imprévisible
    # (événements de vie) qui empêche tout modèle d'être parfait.
    logit = (-1.9 - 4.0 * (presence - 0.8) + 0.28 * absences_consec - 2.2 * (devoirs - 0.7)
             - 0.05 * (quiz - 11) - 0.03 * connexions + 0.35 * (situation == "En emploi")
             + rng.normal(0, 0.9, n))
    abandon = np.where(rng.random(n) < _sigmoide(logit), "Oui", "Non")

    return pd.DataFrame({
        "id_apprenante": [f"APP-{i:05d}" for i in range(1, n + 1)],
        "centre": centre, "programme": programme, "modalite": modalite,
        "tranche_age": age, "niveau_etudes": niveau, "situation": situation,
        "temps_trajet_min": trajet, "ordinateur_personnel": ordinateur, "acces_internet": internet,
        "taux_presence_s4": presence, "absences_consecutives_max": absences_consec.astype(int),
        "retards_s4": retards.astype(int), "devoirs_rendus_s4": devoirs,
        "connexions_lms_semaine": connexions, "note_moyenne_quiz": quiz,
        "abandon": abandon,
    })


if __name__ == "__main__":
    df = generer()
    print(df.head(3).T)
    print("Taux d'abandon :", round((df["abandon"] == "Oui").mean(), 3))
