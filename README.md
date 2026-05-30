# PDF to Image Service 🖼️

Servicio FastAPI de conversión de PDFs a imágenes de alta calidad con optimización de tamaño.

**Características:**
- ✅ Conversión PDF → JPEG/PNG/WebP
- ✅ Alta resolución (DPI configurable: 72-300)
- ✅ Compresión inteligente (<1MB típicamente)
- ✅ Multihoja (combina páginas en imagen larga)
- ✅ Respuestas rápidas
- ✅ Health check para Railway

---

## 🚀 Despliegue en Railway

### 1. Crear el servicio en Railway

```bash
# Login en Railway
railway login

# Crear nuevo proyecto
railway init

# Deploy
railway up
```

### 2. Configurar variable de entorno
En el dashboard de Railway:
- `PORT=8000` (automático)

### 3. Obtener la URL
```
https://tu-servicio.railway.app
```

---

## 📝 Uso del API

### Endpoint 1: Subir PDF como archivo

```bash
curl -X POST "http://localhost:8000/convert" \
  -F "file=@documento.pdf" \
  -F "dpi=150" \
  -F "quality=85" \
  -F "output_format=jpeg" \
  -o resultado.jpg
```

**Parámetros Query:**
- `dpi`: 72-300 (default: 150)
- `quality`: 50-100 (default: 85)
- `output_format`: jpeg|png|webp (default: jpeg)
- `optimize`: true|false (default: true)
- `return_base64`: true|false (default: false)

**Ejemplo con return_base64:**
```bash
curl -X POST "http://localhost:8000/convert" \
  -F "file=@documento.pdf" \
  -F "return_base64=true" \
  | jq '.data' | base64 -d > resultado.jpg
```

---

### Endpoint 2: Enviar PDF en Base64

```bash
# Codificar PDF a base64
PDF_BASE64=$(base64 -w 0 documento.pdf)

# Enviar
curl -X POST "http://localhost:8000/convert-base64" \
  -H "Content-Type: application/json" \
  -d "{\"pdf_base64\": \"$PDF_BASE64\", \"quality\": 85}" \
  | jq '.data' | base64 -d > resultado.jpg
```

---

## 🔧 Desde PHP (Laravel)

### Integración en tu controlador:

```php
// En tu controlador Laravel
private function convertirPdfConServicioPython($pdfContent)
{
    $pdfBase64 = base64_encode($pdfContent);
    
    $client = new \GuzzleHttp\Client();
    
    try {
        $response = $client->post(
            'https://tu-servicio.railway.app/convert-base64',
            [
                'json' => [
                    'pdf_base64' => $pdfBase64,
                    'dpi' => 150,
                    'quality' => 85,
                    'output_format' => 'jpeg',
                    'optimize' => true,
                    'return_base64' => true
                ],
                'timeout' => 30
            ]
        );
        
        $result = json_decode($response->getBody(), true);
        
        if ($result['success']) {
            return base64_decode($result['data']);
        }
        
    } catch (\Exception $e) {
        Log::error('PDF Service error: ' . $e->getMessage());
    }
    
    return null;
}
```

---

## 📊 Comparación de Calidad vs Tamaño

| DPI | Quality | Tamaño | Casos de uso |
|-----|---------|--------|--------------|
| 72  | 90      | 40KB   | Vista previa rápida |
| 150 | 85      | 120KB  | **Recomendado (balance)** |
| 200 | 90      | 200KB  | Máxima calidad |
| 300 | 95      | 400KB  | Impresión |

**Nota:** Tamaños aproximados para documento A4 de 5 páginas.

---

## 🐳 Desarrollo Local

### Con Docker Compose:
```bash
docker-compose up
```

Acceder a: http://localhost:8000

### Sin Docker (Python directo):
```bash
# En Ubuntu/Debian
sudo apt-get install poppler-utils libpoppler-cpp-dev

# En macOS
brew install poppler

# Instalar Python dependencies
pip install -r requirements.txt

# Ejecutar
python main.py
```

---

## 🧪 Testing

### 1. Health Check
```bash
curl http://localhost:8000/health
```

### 2. Test Endpoint (info del servicio)
```bash
curl http://localhost:8000/test
```

### 3. Convertir PDF real
```bash
curl -X POST "http://localhost:8000/convert" \
  -F "file=@documento.pdf" \
  -F "dpi=150" \
  -F "quality=85" \
  -o imagen.jpg

# Ver tamaño
ls -lh imagen.jpg
```

---

## ⚙️ Configuración Avanzada

### Optimización para máxima compresión (<1MB):

```bash
# DPI bajo + calidad baja
curl -X POST "http://localhost:8000/convert" \
  -F "file=@documento.pdf" \
  -F "dpi=120" \
  -F "quality=75" \
  -F "output_format=webp" \
  -o resultado.webp
```

**Recomendaciones por contexto:**

**Para App Móvil (≤500KB):**
```
- DPI: 100-120
- Quality: 75-80
- Format: WebP
```

**Para Web Normal (100-300KB):**
```
- DPI: 150
- Quality: 85
- Format: JPEG (compatible universal)
```

**Para Documentos profesionales (300-800KB):**
```
- DPI: 200
- Quality: 90
- Format: JPEG o PNG
```

---

## 📋 Variables de Entorno

```env
PORT=8000                    # Puerto del servicio
LOG_LEVEL=info              # Nivel de logging
```

---

## 🔍 Logs y Debugging

El servicio log automáticamente:
- Tamaño del PDF recibido
- Páginas detectadas
- Tamaño final de la imagen
- Parámetros usados

Ejemplo:
```
INFO:     📥 Procesando PDF: documento.pdf (2.50MB)
INFO:     ✅ PDF convertido: 10 página(s)
INFO:     🎨 Imagen generada: 10 págs → JPEG 245.3KB (DPI:150, Q:85)
```

---

## 🆘 Troubleshooting

### "Poppler not found"
**Solución:** Instalar Poppler:
- Ubuntu: `sudo apt-get install poppler-utils`
- macOS: `brew install poppler`
- Windows: Se incluye en Docker

### Imagen borrosa
**Solución:** Aumentar DPI:
```bash
# De 150 a 200
-F "dpi=200"
```

### Archivo > 1MB
**Solución:** Reducir calidad o usar WebP:
```bash
# Opción 1: Reducir calidad
-F "quality=70"

# Opción 2: Usar WebP (mejor compresión)
-F "output_format=webp"

# Opción 3: Ambas
-F "dpi=120" -F "quality=75" -F "output_format=webp"
```

---

## 📞 Soporte

Para issues o mejoras, edita `main.py` o contacta al equipo de desarrollo.
