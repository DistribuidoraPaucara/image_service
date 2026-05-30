# Guía de Despliegue en Railway 🚀

## Opción A: Desplegar desde GitHub

### 1. Preparar el repositorio
```bash
# Asegúrate de que python-pdf-service/ esté en el root del repo
ls python-pdf-service/
# Debe tener: main.py, requirements.txt, Dockerfile
```

### 2. Crear en Railway
1. Ve a https://railway.app
2. Click en "New Project"
3. Selecciona "Deploy from GitHub"
4. Autoriza GitHub
5. Selecciona tu repositorio
6. Railway detectará automáticamente el Dockerfile

### 3. Configurar variables de entorno
En el dashboard de Railway → Variables:
```
PORT=8000
```

### 4. Obtener la URL
```
https://tu-proyecto-pdf-service.railway.app
```

---

## Opción B: Desplegar con Railway CLI

### 1. Instalar Railway CLI
```bash
# En Windows (PowerShell)
iwr -useb https://railway.app/install.ps1 | iex

# En macOS/Linux
curl -fsSL https://railway.app/install.sh | sh
```

### 2. Login y deploy
```bash
# Login
railway login

# Cambiar a directorio del servicio
cd python-pdf-service

# Deploy
railway up
```

### 3. Establecer como proyecto
```bash
# Ver servicios
railway projects list

# Asignar servicio
railway link [project-id]
```

---

## Integración con tu Laravel

### 1. Actualizar .env
```env
PDF_IMAGE_SERVICE_ENABLED=true
PDF_IMAGE_SERVICE_URL=https://tu-proyecto-pdf-service.railway.app
```

### 2. Usar en tu código

#### Opción A: Usar el controlador existente
```php
// GET /api/app/stock/imagen?use_python=1
curl "https://tu-api.com/api/app/stock/imagen?use_python=1"
```

#### Opción B: Usar el servicio directamente
```php
// En tu controlador
use App\Services\PdfImageService;

$service = new PdfImageService();
$imageContent = $service->convertir($pdfContent, [
    'dpi' => 150,
    'quality' => 85,
    'format' => 'jpeg',
]);
```

---

## Testing

### 1. Verificar que el servicio está corriendo
```bash
curl https://tu-proyecto-pdf-service.railway.app/health
```

**Respuesta esperada:**
```json
{
    "status": "healthy",
    "service": "pdf-to-image",
    "version": "1.0.0"
}
```

### 2. Probar conversión desde Laravel
```bash
php artisan tinker

$service = new App\Services\PdfImageService();
echo $service->isServiceAvailable() ? "✅ Disponible" : "❌ No disponible";

// Convertir un PDF
$pdf = file_get_contents('documento.pdf');
$imagen = $service->convertir($pdf, ['dpi' => 150, 'quality' => 85]);
file_put_contents('resultado.jpg', $imagen);
```

### 3. Probar con curl
```bash
# Crear PDF de prueba
curl -X POST "https://tu-api.com/api/app/stock/pdf" \
  -H "Authorization: Bearer TOKEN" \
  -o documento.pdf

# Convertir con servicio Python
curl -X POST "https://tu-proyecto-pdf-service.railway.app/convert" \
  -F "file=@documento.pdf" \
  -o imagen.jpg

# Ver tamaño
ls -lh imagen.jpg
```

---

## Monitoreo

### En el Dashboard de Railway
1. Ve a tu proyecto
2. Selecciona el servicio "pdf-service"
3. Tab "Logs" → Ver logs en tiempo real
4. Tab "Monitoring" → Ver CPU, memoria, etc.

### Comandos útiles
```bash
# Ver logs en tiempo real
railway logs

# Ver estado del servicio
railway status

# Ver variables
railway env

# Actualizar variable
railway env PDF_IMAGE_SERVICE_URL="https://nuevo-url.railway.app"
```

---

## Solución de problemas

### Servicio no inicia
```bash
# Ver logs detallados
railway logs --tail

# Verificar que el Dockerfile es válido
docker build -t pdf-service .
```

### Imagen "No such file or directory"
- Verificar que `main.py` está en el directorio correcto
- Verificar permisos: `chmod +x main.py`

### "Poppler not found"
- El Dockerfile incluye `poppler-utils`, no debería fallar
- Si persiste, verificar que se está usando la imagen correcta

### Timeout
- Aumentar timeout en Laravel (config/pdf-image.php):
  ```php
  'timeout' => 120,
  ```

---

## Costos estimados en Railway

- **Primeros $5 gratis** cada mes
- ~$0.00007 por segundo (muy barato)
- Para 100 conversiones/día → ~$0.60/mes

---

## Próximos pasos

1. ✅ Deploy servicio Python en Railway
2. ✅ Configurar variables en Laravel (.env)
3. ✅ Probar endpoint con `?use_python=1`
4. ✅ Monitorear logs en Railway
5. ✅ Si todo funciona, cambiar `PDF_IMAGE_SERVICE_ENABLED=true` en producción

---

## Rollback a ImageMagick local

Si el servicio Python falla, el código **automáticamente** vuelve a ImageMagick local.
No necesitas hacer nada, los cambios son retrocompatibles.

```php
// Sin servicio Python → usa ImageMagick
$this->imagen($request);  // Funciona igual

// Con servicio Python → intenta remotamente, fallback a local
$this->imagen($request);  // Intenta Python, si falla → ImageMagick
```
