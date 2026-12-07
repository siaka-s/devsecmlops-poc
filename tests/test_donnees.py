"""Tests des données : exécutés avant toute promotion (Breck et al., 2017 : tester les données, pas seulement le code)."""
import json
from pathlib import Path

import pytest

from ml.donnees import charger

RAPPORT = Path("rapports/validation.json")
pytestmark = pytest.mark.entrainement


def test_validation_pandera_conforme():
    rapport = json.loads(RAPPORT.read_text())
    refus = {f: r for f, r in rapport.items() if r["statut"] != "conforme"}
    assert not refus, f"Lots refusés par le schéma : {refus}"


def test_volume_minimal():
    assert len(charger("data/apprenantes.csv")) >= 1000, "Trop peu de lignes pour entraîner un modèle fiable"


def test_taux_abandon_plausible():
    df = charger("data/apprenantes.csv")
    taux = (df["abandon"] == "Oui").mean()
    assert 0.05 <= taux <= 0.60, f"Taux d'abandon anormal : {taux:.2%}"


def test_pas_de_fuite_entre_entrainement_et_test():
    ids_train = set(charger("data/apprenantes.csv")["id_apprenante"])
    ids_test = set(charger("data/test_fige.csv")["id_apprenante"])
    assert not ids_train & ids_test, "Des apprenantes du jeu de test figé sont présentes dans l'entraînement"
