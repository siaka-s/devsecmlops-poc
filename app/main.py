"""Service d'IA : alerte précoce sur le risque d'abandon des apprenantes."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import joblib
import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel, Field

CHEMIN_MODELE = os.getenv("CHEMIN_MODELE", "models/model.joblib")
CHEMIN_VERSION = os.getenv("CHEMIN_VERSION", "models/version.json")
JOURNAL = Path(os.getenv("JOURNAL_PREDICTIONS", "/journal/predictions.jsonl"))
VERSION_IMAGE = os.getenv("VERSION_IMAGE", "dev")

modele = joblib.load(CHEMIN_MODELE)
version_modele = json.loads(Path(CHEMIN_VERSION).read_text()) if Path(CHEMIN_VERSION).exists() else {}

app = FastAPI(
    title="Alerte précoce sur le risque d'abandon des apprenantes",
    description=(
        "POC du mémoire (S1) : architecture DevSecMLOps unifiée pour PME. "
        "Après 4 semaines de formation, estime le risque d'abandon d'une apprenante à partir de ses "
        "présences et de son activité sur la plateforme, pour que l'équipe pédagogique puisse l'accompagner. "
        "Aide à la décision : aucune décision automatique n'est prise sur une apprenante."
    ),
    version=VERSION_IMAGE,
)

Centre = Literal["Abidjan-Plateau", "Abidjan-Yopougon", "Bouaké", "Yamoussoukro", "San-Pédro", "Korhogo"]
Programme = Literal["Développement web", "Analyse de données", "Design numérique", "Marketing digital", "Bureautique avancée"]
OuiNon = Literal["Oui", "Non"]


class Apprenante(BaseModel):
    centre: Centre
    programme: Programme
    modalite: Literal["Présentiel", "Hybride", "À distance"]
    tranche_age: Literal["18-24", "25-34", "35-44", "45+"]
    niveau_etudes: Literal["BEPC", "BAC", "BAC+2", "BAC+3 et plus"]
    situation: Literal["Étudiante", "Sans emploi", "En emploi", "Entrepreneure"]
    temps_trajet_min: int = Field(ge=0, le=300, description="Temps de trajet jusqu'au centre, en minutes")
    ordinateur_personnel: OuiNon
    acces_internet: Literal["Fixe", "Mobile", "Aucun"]
    taux_presence_s4: float = Field(ge=0, le=1, description="Part des séances suivies sur les 4 premières semaines")
    absences_consecutives_max: int = Field(ge=0, le=20)
    retards_s4: int = Field(ge=0, le=40)
    devoirs_rendus_s4: float = Field(ge=0, le=1, description="Part des devoirs rendus sur la plateforme")
    connexions_lms_semaine: float = Field(ge=0, le=100, description="Connexions moyennes par semaine à la plateforme")
    note_moyenne_quiz: float = Field(ge=0, le=20)

    model_config = {"json_schema_extra": {"examples": [{
        "centre": "Bouaké", "programme": "Développement web", "modalite": "Présentiel",
        "tranche_age": "25-34", "niveau_etudes": "BAC", "situation": "En emploi",
        "temps_trajet_min": 75, "ordinateur_personnel": "Non", "acces_internet": "Mobile",
        "taux_presence_s4": 0.55, "absences_consecutives_max": 4, "retards_s4": 6,
        "devoirs_rendus_s4": 0.4, "connexions_lms_semaine": 2.5, "note_moyenne_quiz": 9.5}]}}


class Prediction(BaseModel):
    probabilite_abandon: float
    risque: Literal["élevé", "faible"]
    conseil: str
    version_modele: int | None
    version_image: str


@app.get("/health")
def sante() -> dict:
    """Utilisé par la sonde de disponibilité et par le pipeline après chaque déploiement."""
    return {"statut": "ok", "version_image": VERSION_IMAGE, "version_modele": version_modele.get("version_modele")}


@app.post("/predict", response_model=Prediction)
def predire(apprenante: Apprenante) -> Prediction:
    donnees = apprenante.model_dump()
    proba = float(modele.predict_proba(pd.DataFrame([donnees]))[0, 1])
    _journaliser(donnees, proba)
    eleve = proba >= 0.5
    return Prediction(
        probabilite_abandon=round(proba, 4),
        risque="élevé" if eleve else "faible",
        conseil="Proposer un entretien de suivi avec la formatrice référente." if eleve else "Suivi habituel.",
        version_modele=version_modele.get("version_modele"),
        version_image=VERSION_IMAGE,
    )


def _journaliser(donnees: dict, proba: float) -> None:
    """Chaque requête est conservée pour la surveillance de la dérive (aucun identifiant ni nom)."""
    try:
        JOURNAL.parent.mkdir(parents=True, exist_ok=True)
        with JOURNAL.open("a") as f:
            f.write(json.dumps({"horodatage": datetime.now(timezone.utc).isoformat(), **donnees,
                                "probabilite": round(proba, 4)}) + "\n")
    except OSError:
        pass  # la surveillance ne doit jamais faire échouer une prédiction
