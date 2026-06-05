from pathlib import Path
import tempfile

from fastapi import HTTPException, UploadFile, status
from llama_cloud import LlamaCloud
from pydantic import BaseModel, Field

from app.config import get_settings


class CodigoDaFoto(BaseModel):
    codigo: str = Field(
        description="(codigo_superior)_Box (lote da caixa (exemplo: 05-06))_(D float com duas casas decimais)-(A float com duas casas decimais)m exemplo: COQ11-40_Box 05-06_13.05-19.20m, se tiver I, substituir por 1"
    )


def extract_code_with_llama(upload: UploadFile) -> str:
    settings = get_settings()
    if settings.llama_cloud_api_key == "":
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="LLAMA_CLOUD_API_KEY nao configurada no backend.",
        )

    suffix = Path(upload.filename or "imagem.jpg").suffix or ".jpg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
        temp_path = Path(temp_file.name)
        temp_file.write(upload.file.read())

    try:
        client = LlamaCloud(api_key=settings.llama_cloud_api_key)
        uploaded_file = client.files.create(file=str(temp_path), purpose="extract")
        result = client.extract.run(
            file_input=uploaded_file.id,
            configuration={
                "data_schema": CodigoDaFoto.model_json_schema(),
                "extraction_target": "per_doc",
                "cite_sources": True,
                "confidence_scores": True,
            },
        )
    finally:
        temp_path.unlink(missing_ok=True)

    data = result.extract_result
    if not isinstance(data, dict):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Resposta inesperada da LlamaCloud.",
        )

    code = data.get("codigo")
    if code is None or str(code).strip() == "":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Codigo nao encontrado na imagem.",
        )

    return str(code).strip().replace("I", "1").replace("l", "1")
