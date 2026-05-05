from pathlib import Path
import re

import cv2
import numpy as np
import pytesseract
from PIL import Image, ImageOps


pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

PASTA_SAIDA = Path("rotacionadas")
OCR_CONFIG = "--psm 11"
OCR_SCALE = 0.35
FAIXA_DO_TOPO = 0.35


def abrir_imagem_normalizada(caminho_imagem: str) -> tuple[np.ndarray, bool]:
    imagem_pil = Image.open(caminho_imagem)
    orientacao_exif = imagem_pil.getexif().get(274)
    corrigiu_exif = orientacao_exif not in (None, 1)

    imagem_pil = ImageOps.exif_transpose(imagem_pil).convert("RGB")
    imagem_cv = cv2.cvtColor(np.array(imagem_pil), cv2.COLOR_RGB2BGR)

    return imagem_cv, corrigiu_exif


def rotacionar(imagem: np.ndarray, graus: int) -> np.ndarray:
    graus = graus % 360

    if graus == 0:
        return imagem.copy()
    if graus == 90:
        return cv2.rotate(imagem, cv2.ROTATE_90_COUNTERCLOCKWISE)
    if graus == 180:
        return cv2.rotate(imagem, cv2.ROTATE_180)
    if graus == 270:
        return cv2.rotate(imagem, cv2.ROTATE_90_CLOCKWISE)

    raise ValueError(f"Rotacao invalida: {graus}")


def candidatos_por_formato(imagem: np.ndarray) -> list[int]:
    altura, largura = imagem.shape[:2]

    if largura > altura:
        # Foto deitada: o painel que esta na direita precisa ir para o topo.
        return [90, 270]

    # Foto ja em pe: so precisa descobrir se esta de cabeca para baixo.
    return [0, 180]


def reduzir_para_ocr(imagem: np.ndarray) -> Image.Image:
    pequena = cv2.resize(
        imagem,
        None,
        fx=OCR_SCALE,
        fy=OCR_SCALE,
        interpolation=cv2.INTER_AREA,
    )
    pequena_rgb = cv2.cvtColor(pequena, cv2.COLOR_BGR2RGB)
    return Image.fromarray(pequena_rgb)


def ocr_no_topo(imagem: np.ndarray) -> str:
    altura = imagem.shape[0]
    limite = max(1, int(altura * FAIXA_DO_TOPO))
    topo = imagem[:limite, :]

    texto = pytesseract.image_to_string(reduzir_para_ocr(topo), config=OCR_CONFIG)
    return texto.lower()


def contar_palavras_encontradas(texto: str) -> int:
    compacto = re.sub(r"\s+", "", texto.lower())
    score = 0

    # O OCR varia bastante: COQ11 pode virar COA11, C0Q11, COQII etc.
    if any(padrao in compacto for padrao in ("coq", "coa", "c0q", "coall", "coqll")):
        score += 2
    if "box" in compacto or "b0x" in compacto:
        score += 2
    if any(padrao in compacto for padrao in ("d:", "d.", "d;")):
        score += 1
    if any(padrao in compacto for padrao in ("a:", "a.", "a;")):
        score += 1

    return score


def escolher_melhor_rotacao(imagem: np.ndarray) -> tuple[int, int]:
    melhor_score = -1
    melhor_rotacao = 0

    for graus in candidatos_por_formato(imagem):
        candidata = rotacionar(imagem, graus)
        texto = ocr_no_topo(candidata)
        score = contar_palavras_encontradas(texto)
        trecho = " ".join(texto.split())[:120]

        print(f"Rotacao {graus:3d} graus anti-horario: score={score} | topo='{trecho}'")

        if score > melhor_score:
            melhor_score = score
            melhor_rotacao = graus

    if melhor_score == 0:
        print("Aviso: OCR nao achou o painel com confianca; usando o padrao pelo formato.")

    return melhor_rotacao, melhor_score


def salvar_imagem(imagem: np.ndarray, caminho_saida: Path) -> None:
    imagem_rgb = cv2.cvtColor(imagem, cv2.COLOR_BGR2RGB)
    Image.fromarray(imagem_rgb).save(caminho_saida, quality=95)


def corrigir_orientacao(caminho_imagem: str) -> str:
    caminho = Path(caminho_imagem)

    imagem, corrigiu_exif = abrir_imagem_normalizada(str(caminho))
    graus, score = escolher_melhor_rotacao(imagem)

    if graus == 0 and not corrigiu_exif:
        print("Imagem ja esta na orientacao correta.")
        return str(caminho)

    imagem_final = rotacionar(imagem, graus)

    PASTA_SAIDA.mkdir(exist_ok=True)
    caminho_saida = PASTA_SAIDA / caminho.name
    salvar_imagem(imagem_final, caminho_saida)

    print(f"Rotacao escolhida: {graus} graus anti-horario (score={score})")
    print(f"Salvo em: {caminho_saida}")

    return str(caminho_saida)
