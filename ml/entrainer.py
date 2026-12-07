"""Étape 2 : entraîner le modèle. Prétraitement + modèle = un seul objet versionné."""
import json
from pathlib import Path

import joblib
import yaml
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.donnees import CATEGORIELLES, NUMERIQUES, charger, separer


def construire(params: dict) -> Pipeline:
    pretraitement = ColumnTransformer([
        ("num", StandardScaler(), NUMERIQUES),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORIELLES),
    ])
    modele = LogisticRegression(
        C=params["modele"]["C"],
        max_iter=params["modele"]["max_iter"],
        random_state=params["graine"],   # graine fixée = entraînement reproductible
    )
    return Pipeline([("pretraitement", pretraitement), ("modele", modele)])


def main() -> None:
    params = yaml.safe_load(open("params.yaml"))
    X, y = separer(charger("data/apprenantes.csv"))
    pipeline = construire(params)
    pipeline.fit(X, y)
    Path("models").mkdir(exist_ok=True)
    joblib.dump(pipeline, "models/model.joblib")
    Path("rapports").mkdir(exist_ok=True)
    Path("rapports/entrainement.json").write_text(json.dumps({"lignes": len(X), "taux_abandon": round(float(y.mean()), 4)}, indent=2))
    print(f"Modèle entraîné sur {len(X)} apprenantes -> models/model.joblib")


if __name__ == "__main__":
    main()
