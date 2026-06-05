from pathlib import Path
import sys

from llama_cloud import LlamaCloud
from pydantic import BaseModel, Field

from worker.stonetag_worker.files.renamer import limpar_codigo, salvar_com_nome


PASTA_SAIDA = Path("renomeadas")


class CodigoDaFoto(BaseModel):
    codigo: str = Field(
        description="(codigo_superior)_Box (lote da caixa (exemplo: 05-06))_(D float com duas casas decimais)-(A float com duas casas decimais)m exemplo: COQ11-40_Box 05-06_13.05-19.20m, se tiver I, substituir por 1"
    )


def ler_chave_api() -> str:
    raiz = Path(__file__).resolve().parents[1]
    caminhos = [
        raiz / "server" / ".env",
        Path(".env"),
        raiz / ".env",
    ]

    if getattr(sys, "frozen", False):
        caminhos.insert(0, Path(sys.executable).resolve().parent / ".env")

    for arquivo_env in caminhos:
        if not arquivo_env.exists():
            continue

        linhas = arquivo_env.read_text(encoding="utf-8-sig").splitlines()
        for linha in linhas:
            if linha.startswith("LLAMA_CLOUD_API_KEY="):
                return linha.replace("LLAMA_CLOUD_API_KEY=", "").strip()

    return ""


def altera_titulo(imagem_path, codigos_ja_processados=None, pasta_saida=PASTA_SAIDA):
    imagem = Path(imagem_path)
    if not imagem.exists():
        print(f"Imagem nao encontrada: {imagem}")
        return None

    chave_api = ler_chave_api()
    if chave_api == "":
        print("Chave da API nao encontrada em server/.env")
        return None

    cliente = LlamaCloud(api_key=chave_api)

    arquivo = cliente.files.create(
        file=str(imagem),
        purpose="extract",
    )

    resultado = cliente.extract.run(
        file_input=arquivo.id,
        configuration={
            "data_schema": CodigoDaFoto.model_json_schema(),
            "extraction_target": "per_doc",
            "cite_sources": True,
            "confidence_scores": True,
        },
    )

    dados = resultado.extract_result
    if not isinstance(dados, dict):
        print("Resposta inesperada do modelo.")
        return None

    codigo = dados.get("codigo", None)
    if codigo is None:
        print("Codigo nao encontrado na resposta do modelo.")
        return None

    codigo = limpar_codigo(str(codigo))
    if codigo == "":
        print("Codigo vazio na resposta do modelo.")
        return None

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
