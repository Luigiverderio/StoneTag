import os
from pathlib import Path
from PIL import Image


os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[2]
ENTRADAS = [
    ROOT / "assets" / "logo" / "stonetag-logo.png",
    ROOT / "assets" / "icons" / "icone.png",
    ROOT / "assets" / "icons" / "icone.svg",
    ROOT / "assets" / "logo" / "stonetag_icon.png",
    ROOT / "assets" / "logo" / "stonetag_icon.svg",
]
SAIDA = ROOT / "assets" / "icons" / "icone.ico"
TAMANHOS = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]


def criar_canvas_quadrado(imagem: Image.Image) -> Image.Image:
    imagem = imagem.convert("RGBA")
    lado = max(imagem.size)
    canvas = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    x = (lado - imagem.width) // 2
    y = (lado - imagem.height) // 2
    canvas.paste(imagem, (x, y), imagem)
    return canvas


def encontrar_entrada() -> Path:
    for entrada in ENTRADAS:
        if entrada.exists():
            return entrada

    nomes = ", ".join(str(entrada) for entrada in ENTRADAS)
    raise SystemExit(f"Nenhuma imagem de icone encontrada. Caminhos aceitos: {nomes}")


def abrir_svg(caminho: Path) -> Image.Image:
    from PySide6.QtCore import QSize
    from PySide6.QtGui import QColor, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    renderer = QSvgRenderer(str(caminho))

    if not renderer.isValid():
        raise SystemExit(f"SVG invalido: {caminho}")

    imagem_qt = QImage(QSize(1024, 1024), QImage.Format.Format_ARGB32)
    imagem_qt.fill(QColor(0, 0, 0, 0))

    painter = QPainter(imagem_qt)
    renderer.render(painter)
    painter.end()

    temporario = SAIDA.with_suffix(".png")
    imagem_qt.save(str(temporario), "PNG")
    imagem = Image.open(temporario).copy()
    temporario.unlink(missing_ok=True)
    app.quit()
    return imagem


def abrir_imagem(caminho: Path) -> Image.Image:
    if caminho.suffix.lower() == ".svg":
        return abrir_svg(caminho)

    return Image.open(caminho)


def main() -> None:
    entrada = encontrar_entrada()
    SAIDA.parent.mkdir(parents=True, exist_ok=True)

    imagem = abrir_imagem(entrada)
    icone = criar_canvas_quadrado(imagem)
    icone.save(SAIDA, format="ICO", sizes=TAMANHOS)

    print(f"Imagem usada: {entrada}")
    print(f"Icone criado em: {SAIDA}")


if __name__ == "__main__":
    main()
