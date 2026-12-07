"""Étape 3 : évaluer le modèle sur le jeu de test FIGÉ (le même pour le candidat et le champion)."""
import json

import joblib
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score

from ml.donnees import charger, separer


def mesurer(modele, chemin_test: str = "data/test_fige.csv") -> dict:
    X, y = separer(charger(chemin_test))
    pred = modele.predict(X)
    proba = modele.predict_proba(X)[:, 1]
    return {
        "f1": round(float(f1_score(y, pred)), 4),
        "precision": round(float(precision_score(y, pred)), 4),
        "rappel": round(float(recall_score(y, pred)), 4),
        "exactitude": round(float(accuracy_score(y, pred)), 4),
        "roc_auc": round(float(roc_auc_score(y, proba)), 4),
    }


def main() -> None:
    metriques = mesurer(joblib.load("models/model.joblib"))
    with open("metrics.json", "w") as f:
        json.dump(metriques, f, indent=2)
    print("Métriques sur le jeu de test figé :", metriques)


if __name__ == "__main__":
    main()
