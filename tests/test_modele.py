"""Tests du modèle candidat : seuil absolu PUIS comparaison au champion, sur le même jeu de test figé."""
import json
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.entrainement

SEUILS = yaml.safe_load(open("seuils.yaml"))
CANDIDAT = json.loads(Path("metrics.json").read_text()) if Path("metrics.json").exists() else {}
CHAMPION = json.loads(Path("rapports/champion.json").read_text()) if Path("rapports/champion.json").exists() else {}


def test_seuil_absolu():
    assert CANDIDAT["f1"] >= SEUILS["f1_min"], (
        f"F1 du candidat {CANDIDAT['f1']:.4f} < seuil absolu {SEUILS['f1_min']}")


def test_pas_moins_bon_que_le_champion():
    if not CHAMPION.get("f1"):
        pytest.skip("Pas encore de champion : premier modèle")
    plancher = CHAMPION["f1"] - SEUILS["tolerance_champion"]
    assert CANDIDAT["f1"] >= plancher, (
        f"F1 du candidat {CANDIDAT['f1']:.4f} < champion v{CHAMPION['version']} "
        f"({CHAMPION['f1']:.4f}) moins la tolérance {SEUILS['tolerance_champion']}")
