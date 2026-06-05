from pathlib import Path
import re
from shutil import copy2


PASTA_SAIDA = Path("renomeadas")


def limpar_codigo(codigo: str) -> str:
    codigo = codigo.strip()
    codigo = codigo.replace("I", "1")
    codigo = codigo.replace("l", "1")
    return codigo


def limpar_nome_arquivo(nome: str) -> str:
    nome = nome.strip()
    nome = re.sub(r'[<>:"/\\|?*]', "-", nome)
    nome = re.sub(r"\s+", " ", nome)
    nome = nome.strip(" .")
    return nome


def caminho_sem_sobrescrever(caminho: Path) -> Path:
    if not caminho.exists():
        return caminho

    contador = 2
    while True:
        novo_caminho = caminho.with_name(f"{caminho.stem} ({contador}){caminho.suffix}")
        if not novo_caminho.exists():
            return novo_caminho
        contador += 1


def salvar_com_nome(imagem: Path, codigo: str, pasta_saida=PASTA_SAIDA) -> Path:
    imagem = Path(imagem)
    pasta_saida = Path(pasta_saida)
    pasta_saida.mkdir(parents=True, exist_ok=True)

    nome_limpo = limpar_nome_arquivo(codigo)
    if nome_limpo == "":
        nome_limpo = imagem.stem

    caminho_saida = caminho_sem_sobrescrever(
        pasta_saida / f"{nome_limpo}{imagem.suffix.lower()}"
    )
    copy2(imagem, caminho_saida)
    return caminho_saida

