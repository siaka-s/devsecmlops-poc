# Image de production : seulement l'API et le modèle déjà validé.
FROM python:3.12-slim

# Utilisateur sans privilèges : le service ne tourne jamais en root.
RUN useradd --create-home --uid 10001 service
WORKDIR /srv

COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt

COPY ml/__init__.py ml/donnees.py ml/
COPY app/ app/
# Modèle promu par le pipeline (récupéré depuis le registre MLflow, alias « champion »).
COPY models/model.joblib models/version.json models/

ARG VERSION_IMAGE=dev
ENV VERSION_IMAGE=${VERSION_IMAGE} \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN mkdir -p /journal && chown service /journal
USER service
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
