FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# FLASK_APP is overridden per-service at deploy time via --set-env-vars
ENV PORT=8080
ENV FLASK_APP=preprocessing_pipeline.service

CMD python -m flask --app ${FLASK_APP} run --host=0.0.0.0 --port=${PORT}
