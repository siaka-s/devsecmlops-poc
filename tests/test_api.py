"""Tests applicatifs : exécutés à chaque changement, y compris sur les pull requests (sans secrets)."""
import os

import joblib
import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    # Modèle minuscule entraîné sur le jeu de test figé : l'API est testée sans accès au registre.
    from ml.donnees import charger, separer
    from ml.entrainer import construire
    import yaml
    dossier = tmp_path_factory.mktemp("modele")
    X, y = separer(charger("tests/donnees_api.csv"))
    pipe = construire(yaml.safe_load(open("params.yaml"))).fit(X, y)
    joblib.dump(pipe, dossier / "model.joblib")
    os.environ["CHEMIN_MODELE"] = str(dossier / "model.joblib")
    os.environ["JOURNAL_PREDICTIONS"] = str(dossier / "predictions.jsonl")
    from app.main import app
    return TestClient(app)


EXEMPLE = {
    "centre": "Bouaké", "programme": "Développement web", "modalite": "Présentiel",
    "tranche_age": "25-34", "niveau_etudes": "BAC", "situation": "En emploi",
    "temps_trajet_min": 75, "ordinateur_personnel": "Non", "acces_internet": "Mobile",
    "taux_presence_s4": 0.55, "absences_consecutives_max": 4, "retards_s4": 6,
    "devoirs_rendus_s4": 0.4, "connexions_lms_semaine": 2.5, "note_moyenne_quiz": 9.5,
}


def test_sante(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["statut"] == "ok"


def test_prediction_valide(client):
    r = client.post("/predict", json=EXEMPLE)
    assert r.status_code == 200
    assert 0 <= r.json()["probabilite_abandon"] <= 1


def test_entree_invalide_refusee(client):
    r = client.post("/predict", json={**EXEMPLE, "taux_presence_s4": 1.4})
    assert r.status_code == 422
