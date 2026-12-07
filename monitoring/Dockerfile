# Conteneur ponctuel de surveillance : lancé par cron, puis supprimé.
FROM python:3.12-slim
RUN useradd --create-home --uid 10001 surveillance
WORKDIR /srv
COPY requirements-monitoring.txt .
RUN pip install --no-cache-dir --require-hashes -r requirements-monitoring.txt
COPY monitoring/derive.py .
USER surveillance
ENTRYPOINT ["python", "derive.py"]
