# Usar imagen Python con Poppler preinstalado (necesario para pdf2image)
FROM python:3.11-slim

# Instalar dependencias del sistema (Poppler es crítico para pdf2image)
RUN apt-get update && apt-get install -y --no-install-recommends \
    poppler-utils \
    libpoppler-cpp-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copiar requirements e instalar dependencias Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código de la app
COPY main.py .

# Crear directorio temporal
RUN mkdir -p /tmp/pdf-service

# Exponer puerto
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/health')" || exit 1

# Comando para ejecutar
CMD ["python", "main.py"]
