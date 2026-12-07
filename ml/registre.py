"""Dialogue avec le registre MLflow : lire le champion, enregistrer et promouvoir un candidat.

Usage :
  python -m ml.registre champion      # écrit rapports/champion.json (F1 du modèle en service)
  python -m ml.registre enregistrer   # journalise le candidat, puis le promeut « champion »
  python -m ml.registre telecharger   # récupère le champion dans models/ (changement de code seul)
  python -m ml.registre alias <n>     # replace l'alias « champion » sur la version n (retour arrière)

Connexion : variables MLFLOW_TRACKING_URI, MLFLOW_TRACKING_USERNAME, MLFLOW_TRACKING_PASSWORD.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import joblib
import mlflow
import yaml
from mlflow.exceptions import MlflowException
from mlflow.tracking import MlflowClient

NOM_MODELE = "abandon-apprenantes"
ALIAS = "champion"
EXPERIENCE = "devsecmlops-abandon"


def _ecrire(chemin: str, contenu: dict) -> None:
    Path(chemin).parent.mkdir(parents=True, exist_ok=True)
    Path(chemin).write_text(json.dumps(contenu, indent=2))


def _commit() -> str:
    return os.environ.get("GITHUB_SHA") or subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip() or "inconnu"


def _empreinte_donnees() -> str:
    try:
        return yaml.safe_load(open("data/apprenantes.csv.dvc"))["outs"][0]["md5"]
    except Exception:
        return "inconnue"


def champion() -> dict:
    client = MlflowClient()
    try:
        mv = client.get_model_version_by_alias(NOM_MODELE, ALIAS)
    except MlflowException as e:
        # Seule l'absence de modèle signifie « pas encore de champion ».
        # Toute autre erreur (registre injoignable, accès refusé) doit arrêter le pipeline :
        # sinon la comparaison au champion serait sautée en silence.
        if e.error_code not in ("RESOURCE_DOES_NOT_EXIST", "INVALID_PARAMETER_VALUE"):
            raise
        info = {"version": None, "f1": None}
    else:
        f1 = client.get_run(mv.run_id).data.metrics.get("f1")
        info = {"version": int(mv.version), "f1": f1, "run_id": mv.run_id}
    _ecrire("rapports/champion.json", info)
    print("Champion actuel :", info)
    return info


def enregistrer() -> None:
    mlflow.set_experiment(EXPERIENCE)
    params = yaml.safe_load(open("params.yaml"))
    metriques = json.load(open("metrics.json"))
    modele = joblib.load("models/model.joblib")
    with mlflow.start_run() as run:
        mlflow.set_tags({"git_commit": _commit(), "donnees_md5": _empreinte_donnees()})
        mlflow.log_params({"graine": params["graine"], **{f"modele_{k}": v for k, v in params["modele"].items()}})
        mlflow.log_metrics(metriques)
        for f in ["rapports/validation.json", "rapports/entrainement.json", "seuils.yaml"]:
            if Path(f).exists():
                mlflow.log_artifact(f)
        info = mlflow.sklearn.log_model(modele, artifact_path="modele", registered_model_name=NOM_MODELE)
    client = MlflowClient()
    version = max(int(v.version) for v in client.search_model_versions(f"name='{NOM_MODELE}'")
                  if v.run_id == run.info.run_id)
    client.set_registered_model_alias(NOM_MODELE, ALIAS, str(version))
    _ecrire("models/version.json", {"version_modele": version, "run_id": run.info.run_id, "f1": metriques["f1"]})
    print(f"Candidat promu : {NOM_MODELE} version {version} -> alias « {ALIAS} »")


def telecharger() -> None:
    info = champion()
    if info["version"] is None:
        sys.exit("Aucun champion dans le registre : il faut d'abord un entraînement (nouvelle version des données).")
    modele = mlflow.sklearn.load_model(f"models:/{NOM_MODELE}@{ALIAS}")
    Path("models").mkdir(exist_ok=True)
    joblib.dump(modele, "models/model.joblib")
    _ecrire("models/version.json", {"version_modele": info["version"], "run_id": info["run_id"], "f1": info["f1"]})
    print(f"Champion version {info['version']} téléchargé dans models/model.joblib")


def alias(version: str) -> None:
    MlflowClient().set_registered_model_alias(NOM_MODELE, ALIAS, version)
    print(f"Alias « {ALIAS} » replacé sur la version {version}")


if __name__ == "__main__":
    commandes = {"champion": champion, "enregistrer": enregistrer, "telecharger": telecharger}
    if len(sys.argv) == 3 and sys.argv[1] == "alias":
        alias(sys.argv[2])
    elif len(sys.argv) == 2 and sys.argv[1] in commandes:
        commandes[sys.argv[1]]()
    else:
        sys.exit(__doc__)
