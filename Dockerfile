FROM python:3.11-slim
WORKDIR /srv
RUN pip install --no-cache-dir "flask>=3,<4" vosk gunicorn espeakng-loader numpy onnxruntime
# Offline speech models for speech to text (Vosk small Hindi and Indian English). No keys needed.
# If the download fails the app still starts and says the speech model is missing; the typed fallback keeps working.
COPY scripts/get_models.py scripts/get_models.py
RUN MODEL_DIR=/models python scripts/get_models.py || echo "model download failed; the app will start without speech models"
COPY app/ app/
ENV MODEL_DIR=/models BOLKHATA_DB=/data/bolkhata.db PORT=3000
EXPOSE 3000
# One worker on purpose: unconfirmed drafts live in memory and must stay with the same process.
CMD ["gunicorn", "-b", "0.0.0.0:3000", "-w", "1", "--threads", "4", "--timeout", "120", "--chdir", "app", "server:app"]
