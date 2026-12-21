from pathlib import Path
import os
import re
import sys

import cv2
import numpy as np
import pytesseract
from PIL import Image, ImageOps


PASTA_SAIDA = Path("rotacionadas")
OCR_CONFIG = "--psm 11"
OCR_SCALE = 0.35
OCR_FULL_FALLBACK_SCALE = 0.5
FAIXA_DO_TOPO = 0.35
TESSDATA_DIR = None
ANGULOS = [0, 90, 180, 270]
LARGURA_DECISAO = 1400


def pasta_base_aplicativo() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent


def configurar_tesseract() -> None:
    global TESSDATA_DIR

    candidatos = [
        pasta_base_aplicativo() / "tesseract" / "tesseract.exe",
        Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
    ]

    for candidato in candidatos:
        if not candidato.exists():
            continue

        pytesseract.pytesseract.tesseract_cmd = str(candidato)
        tessdata = candidato.parent / "tessdata"

        if tessdata.exists():
            TESSDATA_DIR = tessdata
            os.environ["TESSDATA_PREFIX"] = str(tessdata)

        return

    raise RuntimeError(
        "Tesseract OCR nao encontrado. Instale em 'C:\\Program Files\\Tesseract-OCR' "
        "ou empacote junto ao executavel."
    )


configurar_tesseract()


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


def reduzir_para_decisao(imagem: np.ndarray, largura_alvo: int = LARGURA_DECISAO) -> np.ndarray:
    altura, largura = imagem.shape[:2]
    if largura <= largura_alvo:
        return imagem

    escala = largura_alvo / largura
    nova = (largura_alvo, max(1, int(altura * escala)))
    return cv2.resize(imagem, nova, interpolation=cv2.INTER_AREA)


def ordem_de_desempate_por_formato(imagem: np.ndarray) -> list[int]:
    altura, largura = imagem.shape[:2]

    if largura > altura:
        preferidos = [90, 270]
    else:
        preferidos = [0, 180]

    return preferidos + [graus for graus in ANGULOS if graus not in preferidos]


def imagem_para_pil(imagem: np.ndarray) -> Image.Image:
    imagem_rgb = cv2.cvtColor(imagem, cv2.COLOR_BGR2RGB)
    return Image.fromarray(imagem_rgb)


def reduzir_para_ocr(imagem: np.ndarray) -> Image.Image:
    pequena = cv2.resize(
        imagem,
        None,
        fx=OCR_SCALE,
        fy=OCR_SCALE,
        interpolation=cv2.INTER_AREA,
    )
    return imagem_para_pil(pequena)


def ocr_no_topo(imagem: np.ndarray, reduzir: bool = True) -> str:
    altura = imagem.shape[0]
    limite = max(1, int(altura * FAIXA_DO_TOPO))
    topo = imagem[:limite, :]

    imagem_ocr = reduzir_para_ocr(topo) if reduzir else imagem_para_pil(topo)
    texto = pytesseract.image_to_string(imagem_ocr, config=OCR_CONFIG)
    return texto.lower()


def ocr_na_imagem_inteira(imagem: np.ndarray) -> str:
    imagem_ocr = cv2.resize(
        imagem,
        None,
        fx=OCR_FULL_FALLBACK_SCALE,
        fy=OCR_FULL_FALLBACK_SCALE,
        interpolation=cv2.INTER_AREA,
    )
    texto = pytesseract.image_to_string(imagem_para_pil(imagem_ocr), config=OCR_CONFIG)
    return texto.lower()


def contar_palavras_encontradas(texto: str) -> int:
    compacto = re.sub(r"\s+", "", texto.lower())
    score = 0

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
    pequena = reduzir_para_decisao(imagem)
    prioridade = ordem_de_desempate_por_formato(imagem)

    scores: dict[int, int] = {}
    for graus in prioridade:
        candidata = rotacionar(pequena, graus)
        texto = ocr_no_topo(candidata, reduzir=False)
        scores[graus] = contar_palavras_encontradas(texto)
        trecho = " ".join(texto.split())[:120]
        print(f"Rotacao {graus:3d} graus anti-horario: score={scores[graus]} | topo='{trecho}'")

    melhor_score = max(scores.values())

    if melhor_score == 0:
        print("OCR no topo nao achou o painel; tentando fallback na imagem inteira.")
        scores = {}
        for graus in prioridade:
            candidata = rotacionar(pequena, graus)
            texto = ocr_na_imagem_inteira(candidata)
            scores[graus] = contar_palavras_encontradas(texto)
            trecho = " ".join(texto.split())[:120]
            print(
                f"Fallback rotacao {graus:3d} graus anti-horario: "
                f"score={scores[graus]} | texto='{trecho}'"
            )

        melhor_score = max(scores.values())

    if melhor_score == 0:
        rotacao_fallback = prioridade[0]
        print(
            "Aviso: OCR nao achou o painel em nenhum angulo; "
            f"usando fallback por formato ({rotacao_fallback} graus)."
        )
        return rotacao_fallback, 0

    melhor_rotacao = next(graus for graus in prioridade if scores[graus] == melhor_score)
    return melhor_rotacao, melhor_score


def salvar_imagem(imagem: np.ndarray, caminho_saida: Path) -> None:
    imagem_rgb = cv2.cvtColor(imagem, cv2.COLOR_BGR2RGB)
    Image.fromarray(imagem_rgb).save(caminho_saida, quality=95)


def corrigir_orientacao(caminho_imagem: str, pasta_saida: Path = PASTA_SAIDA) -> str:
    caminho = Path(caminho_imagem)
    pasta_saida = Path(pasta_saida)

    imagem, corrigiu_exif = abrir_imagem_normalizada(str(caminho))
    graus, score = escolher_melhor_rotacao(imagem)

    if graus == 0 and not corrigiu_exif:
        if score == 0:
            print("Orientacao incerta: a foto foi mantida sem rotacao.")
        else:
            print("Imagem ja esta na orientacao correta.")
        return str(caminho)

    imagem_final = rotacionar(imagem, graus)

    pasta_saida.mkdir(parents=True, exist_ok=True)
    caminho_saida = pasta_saida / caminho.name
    salvar_imagem(imagem_final, caminho_saida)

    print(f"Rotacao escolhida: {graus} graus anti-horario (score={score})")
    print(f"Salvo em: {caminho_saida}")

    return str(caminho_saida)
