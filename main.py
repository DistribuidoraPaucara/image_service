"""
PDF a Imagen - Servicio de conversión con alta calidad
FastAPI service para convertir PDFs a imágenes optimizadas
"""
import io
import os
import base64
import logging
import tempfile
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, File, UploadFile, HTTPException, Query, Body
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field
from pdf2image import convert_from_bytes
from PIL import Image
import uvicorn

# ================== CARGAR .ENV ==================
load_dotenv()

# ================== CONFIGURAR POPPLER ==================
# Añadir rutas de Poppler al PATH para que pdf2image las encuentre
poppler_paths = [
    r'C:\poppler\Library\bin',
    r'C:\Program Files\Poppler\Library\bin',
    r'C:\Program Files (x86)\Poppler\Library\bin',
]

for path in poppler_paths:
    if os.path.exists(path):
        os.environ['PATH'] = path + os.pathsep + os.environ.get('PATH', '')
        logging.info(f'✅ Poppler encontrado en: {path}')
        break

# ================== CONFIGURACIÓN ==================
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="PDF to Image Service",
    description="Convierte PDFs a imágenes de alta calidad y bajo peso",
    version="1.0.0"
)

# ================== MODELOS ==================
class ConvertBase64Request(BaseModel):
    """Modelo para convertir PDF en base64"""
    pdf_base64: str = Field(..., description="PDF codificado en base64")
    dpi: int = Field(150, ge=72, le=300, description="Resolución DPI (72-300)")
    quality: int = Field(85, ge=50, le=100, description="Calidad JPEG (50-100)")
    output_format: str = Field("jpeg", pattern="^(jpeg|png|webp)$", description="Formato de salida")
    optimize: bool = Field(True, description="Optimizar imagen para web")

# Configuración de límites
MAX_PDF_SIZE_MB = 10
MAX_PAGES = 100
# Crear carpeta temp en la ubicación correcta según el SO
TEMP_DIR = Path(tempfile.gettempdir()) / "pdf-service"
TEMP_DIR.mkdir(parents=True, exist_ok=True)

# ================== ENDPOINTS ==================

@app.get("/health")
async def health_check():
    """Health check para Railway"""
    return {
        "status": "healthy",
        "service": "pdf-to-image",
        "version": "1.0.0"
    }


@app.post("/convert")
async def convert_pdf(
    file: UploadFile = File(...),
    dpi: int = Query(150, ge=72, le=300),
    quality: int = Query(85, ge=50, le=100),
    output_format: str = Query("jpeg", pattern="^(jpeg|png|webp)$"),
    optimize: bool = Query(True),
    return_base64: bool = Query(False),
):
    """
    Convierte un PDF a imagen de alta calidad.

    **Parámetros:**
    - `dpi`: Resolución (72-300, default 150)
    - `quality`: Calidad de compresión (50-100, default 85)
    - `output_format`: Formato de salida (jpeg, png, webp)
    - `optimize`: Optimizar imagen para web (default True)
    - `return_base64`: Retornar como base64 en JSON (default False)

    **Retorna:**
    - Imagen binaria (default) o JSON con base64
    """

    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="File must be a PDF")

    try:
        # Validar tamaño
        contents = await file.read()
        file_size_mb = len(contents) / (1024 * 1024)

        if file_size_mb > MAX_PDF_SIZE_MB:
            raise HTTPException(
                status_code=413,
                detail=f"PDF exceeds {MAX_PDF_SIZE_MB}MB limit"
            )

        logger.info(f"📥 Procesando PDF: {file.filename} ({file_size_mb:.2f}MB)")

        # Convertir PDF a imágenes
        images = convert_from_bytes(
            contents,
            dpi=dpi,
            first_page=1,
            last_page=MAX_PAGES,
            fmt='ppm'  # PPM es rápido internamente
        )

        if not images:
            raise HTTPException(status_code=400, detail="No valid pages in PDF")

        logger.info(f"✅ PDF convertido: {len(images)} página(s)")

        # Convertir a imagen única (concatenar verticamente)
        if len(images) == 1:
            output_image = images[0]
        else:
            # Combinar todas las páginas en una imagen larga
            total_width = images[0].width
            total_height = sum(img.height for img in images)

            combined = Image.new(
                'RGB',
                (total_width, total_height),
                color='white'
            )

            y_offset = 0
            for img in images:
                # Convertir a RGB si es necesario
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                combined.paste(img, (0, y_offset))
                y_offset += img.height

            output_image = combined

        # Asegurar que es RGB
        if output_image.mode != 'RGB':
            output_image = output_image.convert('RGB')

        # Optimizar y comprimir
        output_buffer = io.BytesIO()

        if output_format == 'jpeg':
            optimize_kwargs = {
                'format': 'JPEG',
                'quality': quality,
                'optimize': optimize,
                'progressive': True,
            }
            output_image.save(output_buffer, **optimize_kwargs)

        elif output_format == 'png':
            optimize_kwargs = {
                'format': 'PNG',
                'optimize': optimize,
            }
            output_image.save(output_buffer, **optimize_kwargs)

        elif output_format == 'webp':
            optimize_kwargs = {
                'format': 'WEBP',
                'quality': quality,
                'method': 6,  # Máxima compresión
            }
            output_image.save(output_buffer, **optimize_kwargs)

        output_buffer.seek(0)
        output_data = output_buffer.getvalue()
        output_size_kb = len(output_data) / 1024

        logger.info(
            f"🎨 Imagen generada: {len(images)} págs → "
            f"{output_format.upper()} {output_size_kb:.1f}KB "
            f"(DPI:{dpi}, Q:{quality})"
        )

        # Retornar
        if return_base64:
            return JSONResponse({
                "success": True,
                "format": output_format,
                "size_kb": round(output_size_kb, 2),
                "pages": len(images),
                "dpi": dpi,
                "quality": quality,
                "data": base64.b64encode(output_data).decode('utf-8')
            })
        else:
            # Response con los bytes en memoria (FileResponse espera la ruta de un
            # archivo en disco: con un BytesIO fallaba siempre con 500).
            return Response(
                content=output_data,
                media_type=f"image/{output_format}",
                headers={
                    "Content-Disposition": f'attachment; filename="document.{output_format}"',
                    "X-Image-Size-KB": str(round(output_size_kb, 2)),
                    "X-Pages": str(len(images)),
                    "X-DPI": str(dpi),
                    "X-Quality": str(quality),
                }
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error procesando PDF: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/convert-base64")
async def convert_pdf_base64(request: ConvertBase64Request):
    """
    Convierte un PDF (en base64) a imagen de alta calidad.

    **Body JSON:**
    ```json
    {
        "pdf_base64": "JVBERi0xLjQK...",
        "dpi": 150,
        "quality": 85,
        "output_format": "jpeg",
        "optimize": true
    }
    ```
    """
    try:
        # Validar que pdf_base64 no esté vacío
        if not request.pdf_base64 or len(request.pdf_base64) < 100:
            raise ValueError("PDF base64 muy corto - probablemente inválido")

        logger.info(f"🐍 Decodificando base64: {len(request.pdf_base64)} caracteres")

        # Decodificar base64 con validación
        try:
            pdf_data = base64.b64decode(request.pdf_base64)
        except Exception as e:
            logger.error(f"❌ Error decodificando base64: {str(e)}")
            raise ValueError(f"Base64 inválido: {str(e)}")

        logger.info(f"✅ PDF decodificado: {len(pdf_data)} bytes")

        # Crear un UploadFile simulado
        file = UploadFile(
            file=io.BytesIO(pdf_data),
            size=len(pdf_data),
            filename="document.pdf"
        )

        return await convert_pdf(
            file=file,
            dpi=request.dpi,
            quality=request.quality,
            output_format=request.output_format,
            optimize=request.optimize,
            return_base64=True
        )

    except ValueError as e:
        logger.error(f"❌ Error decodificando base64: {str(e)}", exc_info=True)
        raise HTTPException(status_code=400, detail=f"PDF base64 inválido: {str(e)}")
    except Exception as e:
        logger.error(f"❌ Error en convert_base64: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error procesando PDF: {str(e)}")


@app.get("/test")
async def test_endpoint():
    """Endpoint de prueba - retorna información del servicio"""
    return {
        "message": "PDF to Image Service is running",
        "endpoints": {
            "POST /convert": "Envía un PDF como multipart/form-data",
            "POST /convert-base64": "Envía un PDF en base64",
            "GET /health": "Health check"
        },
        "parameters": {
            "dpi": "72-300 (default: 150)",
            "quality": "50-100 (default: 85)",
            "output_format": "jpeg|png|webp (default: jpeg)",
            "optimize": "true|false (default: true)"
        }
    }


# ================== MAIN ==================
if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        log_level="info"
    )
