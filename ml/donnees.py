"""Chargement des données d'apprenantes (présences des 4 premières semaines + activité Moodle)."""
import pandas as pd

CIBLE = "abandon"
IDENTIFIANT = "id_apprenante"
NUMERIQUES = [
    "temps_trajet_min", "taux_presence_s4", "absences_consecutives_max", "retards_s4",
    "devoirs_rendus_s4", "connexions_lms_semaine", "note_moyenne_quiz",
]
CATEGORIELLES = [
    "centre", "programme", "modalite", "tranche_age", "niveau_etudes",
    "situation", "ordinateur_personnel", "acces_internet",
]
VARIABLES = NUMERIQUES + CATEGORIELLES


def charger(chemin: str) -> pd.DataFrame:
    return pd.read_csv(chemin)


def separer(df: pd.DataFrame):
    """Renvoie les variables explicatives X et la cible y (1 = l'apprenante abandonne)."""
    return df[VARIABLES].copy(), (df[CIBLE] == "Oui").astype(int)
