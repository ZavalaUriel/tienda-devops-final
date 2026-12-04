# syntax=docker/dockerfile:1
# --- Etapa 1: instala dependencias en un entorno virtual ---
FROM python:3.12-slim AS dependencias
WORKDIR /app
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# --- Etapa 2: imagen final, sin herramientas de construccion ---
FROM python:3.12-slim
# Identifica de que commit sale la imagen; la version de negocio llega al desplegar
ARG COMMIT=desconocido
LABEL org.opencontainers.image.source="https://github.com/ZavalaUriel/tienda-devops-final" \
      org.opencontainers.image.revision=$COMMIT \
      org.opencontainers.image.description="API de la tienda - proyecto final GEPRDESO"
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    APP_VERSION=sha-$COMMIT
WORKDIR /app
COPY --from=dependencias /opt/venv /opt/venv
COPY app/ ./app/
RUN useradd --create-home --uid 10001 appuser
USER 10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/salud')"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
