# syntax=docker/dockerfile:1

# Imagen base fijada por digest: cada build usa exactamente la misma base.
# Para actualizar: docker buildx imagetools inspect python:3.11-alpine3.25
# y reemplazar el sha256 (Dependabot lo hace automáticamente).
# Alpine en vez de Debian slim: misma app con bastante menos peso y menos paquetes
# (menos CVE). Todas las dependencias Python tienen wheels musllinux: no se compila nada.

# =====================================================================
# Etapa 1: dependencias Python en un entorno virtual (pip solo se usa aquí)
# =====================================================================
FROM python:3.11-alpine3.25@sha256:59604d75b47cfb5aa59c56705a74c886877b09a68f9f2b3e16e7b95a0d504a5d AS deps

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

COPY requirements.txt /tmp/requirements.txt
# --only-binary: si algún paquete no tuviera wheel para Alpine, el build falla
# en vez de intentar compilarlo (no hay compiladores en la imagen).
# Al final se quita pip del entorno virtual: la imagen final no lo necesita.
RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --only-binary=:all: -r /tmp/requirements.txt \
    && /opt/venv/bin/pip uninstall -y pip setuptools \
    && find /opt/venv -name '__pycache__' -type d -prune -exec rm -rf {} +

# =====================================================================
# Etapa 2: imagen final (Python + Poppler, sin pip, sin cabeceras -dev, sin root)
# =====================================================================
FROM python:3.11-alpine3.25@sha256:59604d75b47cfb5aa59c56705a74c886877b09a68f9f2b3e16e7b95a0d504a5d

# Paquetes de ejecución:
# - poppler-utils: pdftoppm/pdfinfo, que pdf2image ejecuta (no necesita libpoppler-cpp-dev)
# - tini: PID 1 liviano que reenvía señales (parada limpia de uvicorn) y limpia
#   procesos huérfanos (pdftoppm se lanza como subproceso)
# Se quitan pip/setuptools del Python del sistema: no se usan y arrastran CVE.
# Usuario sin privilegios (UID fijo) para ejecutar el servicio.
RUN apk upgrade --no-cache \
    && apk add --no-cache poppler-utils tini \
    && python -m pip uninstall -y pip setuptools wheel \
    && rm -rf /root/.cache /tmp/* \
    && addgroup -S -g 10001 app \
    && adduser -S -D -H -u 10001 -G app -s /sbin/nologin app

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

WORKDIR /app

# Código y dependencias con dueño root: el usuario app solo puede leerlos.
# Lo único escribible es /tmp (pdf2image y el servicio crean ahí sus temporales).
COPY --from=deps /opt/venv /opt/venv
COPY main.py ./

USER app

EXPOSE 8000

# Healthcheck con la librería estándar (antes usaba "requests", que no está instalado,
# así que siempre fallaba). Respeta $PORT, que Railway puede cambiar.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/health' % os.environ.get('PORT','8000'), timeout=4)" || exit 1

ENTRYPOINT ["/sbin/tini", "--"]
CMD ["python", "main.py"]
