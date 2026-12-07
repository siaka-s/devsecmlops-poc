"""Schéma Pandera : un lot de données qui ne le respecte pas est refusé avant tout entraînement."""
import pandera as pa
from pandera import Check, Column

from ml.referentiels import AGES, CENTRES, INTERNET, MODALITES, NIVEAUX, OUI_NON, PROGRAMMES, SITUATIONS

SCHEMA_APPRENANTES = pa.DataFrameSchema(
    {
        "id_apprenante": Column(str, Check.str_matches(r"^APP-\d{5}$"), unique=True),
        "centre": Column(str, Check.isin(CENTRES)),
        "programme": Column(str, Check.isin(PROGRAMMES)),
        "modalite": Column(str, Check.isin(MODALITES)),
        "tranche_age": Column(str, Check.isin(AGES)),
        "niveau_etudes": Column(str, Check.isin(NIVEAUX)),
        "situation": Column(str, Check.isin(SITUATIONS)),
        "temps_trajet_min": Column(int, Check.in_range(0, 300)),
        "ordinateur_personnel": Column(str, Check.isin(OUI_NON)),
        "acces_internet": Column(str, Check.isin(INTERNET)),
        "taux_presence_s4": Column(float, Check.in_range(0, 1)),
        "absences_consecutives_max": Column(int, Check.in_range(0, 20)),
        "retards_s4": Column(int, Check.in_range(0, 40)),
        "devoirs_rendus_s4": Column(float, Check.in_range(0, 1)),
        "connexions_lms_semaine": Column(float, Check.in_range(0, 100)),
        "note_moyenne_quiz": Column(float, Check.in_range(0, 20)),
        "abandon": Column(str, Check.isin(OUI_NON)),
    },
    strict=True,      # aucune colonne en trop
    coerce=False,     # aucun type n'est « réparé » en silence
)
