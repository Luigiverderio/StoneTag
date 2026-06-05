from pathlib import Path

from ..image.rotator import abrir_imagem_normalizada, ocr_no_topo


def text_preview_from_image(image_path: Path, limit: int = 240) -> str:
    imagem, _ = abrir_imagem_normalizada(str(image_path))
    texto = ocr_no_topo(imagem, reduzir=True)
    return " ".join(texto.split())[:limit]
