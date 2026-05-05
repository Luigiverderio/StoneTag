from pathlib import Path
import re
from shutil import copy2
import sys

from llama_cloud import LlamaCloud
from pydantic import BaseModel, Field


PASTA_SAIDA = Path('renomeadas')

def altera_titulo(imagem_path, codigos_ja_processados=None, pasta_saida=PASTA_SAIDA):
    imagem = Path(imagem_path)
    if not imagem.exists():
        print(f"Imagem nao encontrada: {imagem}")
        return

    chave_api = ler_chave_api()
    if chave_api == "":
        print("Chave da API nao encontrada no arquivo .env")
        return
    
    cliente = LlamaCloud(api_key=chave_api)

    arquivo = cliente.files.create(
        file=str(imagem),
        purpose="extract",
    )

    resultado = cliente.extraction.extract(
        file_id=arquivo.id,
        data_schema=CodigoDaFoto.model_json_schema(),
        config={
            "extraction_mode": "MULTIMODAL",
            "extraction_target": "PER_DOC",
            "cite_sources": True,
            "confidence_scores": True,
        },
    )

    dados = resultado.data
    if not isinstance(dados, dict):
        print("Resposta inesperada do modelo.")
        return

    codigo = dados.get("codigo", None)
    if codigo is None:
        print("Codigo nao encontrado na resposta do modelo.")
        return

    codigo = limpar_codigo(str(codigo))
    if codigo == "":
        print("Codigo vazio na resposta do modelo.")
        return

    if codigos_ja_processados is not None and codigo in codigos_ja_processados:
        print(f"Codigo encontrado: {codigo}")
        print("Codigo ja processado, nao vou salvar outra copia.")
        return {
            "codigo": codigo,
            "caminho_salvo": None,
            "duplicada_por_codigo": True,
        }

    caminho_saida = salvar_com_nome(imagem, codigo, pasta_saida)
    print(f"Codigo encontrado: {codigo}")
    print(f"Salvo em: {caminho_saida}")
    return {
        "codigo": codigo,
        "caminho_salvo": caminho_saida,
        "duplicada_por_codigo": False,
    }
      

def ler_chave_api() -> str:
    caminhos = [Path(".env"), Path(__file__).resolve().parent / ".env"]

    if getattr(sys, "frozen", False):
        caminhos.insert(0, Path(sys.executable).resolve().parent / ".env")

    for arquivo_env in caminhos:
        if not arquivo_env.exists():
            continue

        linhas = arquivo_env.read_text(encoding="utf-8").splitlines()
        for linha in linhas:
            if linha.startswith("LLAMA_CLOUD_API_KEY="):
                return linha.replace("LLAMA_CLOUD_API_KEY=", "").strip()

    return ""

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
    pasta_saida = Path(pasta_saida)
    pasta_saida.mkdir(exist_ok=True)

    nome_limpo = limpar_nome_arquivo(codigo)
    if nome_limpo == "":
        nome_limpo = imagem.stem

    caminho_saida = caminho_sem_sobrescrever(pasta_saida / f"{nome_limpo}{imagem.suffix.lower()}")
    copy2(imagem, caminho_saida)
    return caminho_saida

class CodigoDaFoto(BaseModel):
    codigo: str = Field(
        description="(codigo_superior)_Box (lote da caixa (exemplo: 05-06))_(D float com duas casas decimais)-(A float com duas casas decimais)m exemplo: COQ11-40_Box 05-06_13.05-19.20m, se tiver I, substituir por 1"
    )
