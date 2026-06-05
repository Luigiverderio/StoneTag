from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from legacy.renomeia_imagem_llama_legacy import altera_titulo
from worker.stonetag_worker.image.rotator import corrigir_orientacao


PASTA = Path("imagens")
ROTACIONADAS = Path("rotacionadas")
EXTENSOES = {".jpg", ".jpeg", ".png", ".JPG", ".JPEG", ".PNG"}


def run() -> None:
    imagens = [f for f in PASTA.iterdir() if f.suffix in EXTENSOES]

    print(f"{len(imagens)} imagens encontradas em imagens.\n")

    for imagem in imagens:
        print(f"--- {imagem.name}")
        corrigir_orientacao(str(imagem))
        print()

    imagens_rotacionadas = [f for f in ROTACIONADAS.iterdir() if f.suffix in EXTENSOES]

    for imagem in imagens_rotacionadas:
        print(f"--- {imagem.name}")
        altera_titulo(str(imagem))
        print()


if __name__ == "__main__":
    run()
