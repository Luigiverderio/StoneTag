from pathlib import Path
from rotaciona_imagem import corrigir_orientacao
from renomeia_imagem import altera_titulo


PASTA = Path("imagens")  # <- troque pelo caminho da sua pasta
ROTACIONADAS = Path('rotacionadas')


extensoes = {".jpg", ".jpeg", ".png", ".JPG", ".JPEG", ".PNG"}

imagens = [f for f in PASTA.iterdir() if f.suffix in extensoes]

print(f"{len(imagens)} imagens encontradas em imagens.\n")

# Rotaciona as imagens
for imagem in imagens:
    print(f"--- {imagem.name}")
    corrigir_orientacao(str(imagem))
    print()


imagens = [f for f in ROTACIONADAS.iterdir() if f.suffix in extensoes]

# Renomeia as imagens, somente que ainda não foram processadas
for imagem in imagens:
    print(f"--- {imagem.name}")
    altera_titulo(str(imagem))
    print()

