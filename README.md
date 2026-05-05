# StoneTag

Aplicativo desktop para processar fotos de etiquetas técnicas, corrigir a orientação e salvar cada imagem com o código identificado na própria etiqueta.

![Interface do StoneTag](assets/ui-preview.png)

## Recursos

- Seleção de várias fotos pela interface.
- Correção automática de orientação.
- Extração do código da etiqueta com LlamaCloud.
- Renomeação padronizada das imagens.
- Prevenção de sobrescrita com `nome (2).jpg`.
- Controle de duplicatas por código durante o lote.
- Barra de progresso e contador de fotos processadas.
- Build para Windows com PyInstaller.

## Requisitos

- Python 3.11+
- Tesseract OCR
- Chave da API da LlamaCloud

## Instalação

```powershell
pip install -r requirements.txt
```

Crie o arquivo `.env` a partir do exemplo:

```powershell
copy .env.example .env
```

Preencha:

```env
LLAMA_CLOUD_API_KEY=sua_chave_aqui
```

## Uso

Abra a interface:

```bat
abrir_interface.bat
```

Ou rode diretamente:

```powershell
python interface.py
```

Fluxo na interface:

1. Selecione as fotos.
2. Escolha a pasta de saída.
3. Clique em `Processar`.
4. Abra a pasta final em `Abrir resultado`.

## Terminal

Também é possível executar o fluxo antigo por terminal:

```powershell
python main.py
```

Nesse modo, o projeto usa:

```text
imagens/
rotacionadas/
renomeadas/
```

## Executável

Instale as dependências de desenvolvimento:

```powershell
pip install -r requirements-dev.txt
```

Gere o `.exe`:

```bat
build_exe.bat
```

Saída:

```text
dist/StoneTag.exe
```

O build atual empacota o Tesseract local, o ícone do aplicativo e o `.env` da máquina usada no build.

> Não distribua publicamente um `.exe` gerado com uma chave real de API embutida.

## Ícone

Para trocar o ícone:

```text
assets/icone.svg
```

Depois rode:

```powershell
python converter_png_para_ico.py
```

O build usa:

```text
assets/icone.ico
```

## Estrutura

```text
StoneTag/
  assets/
  interface.py
  main.py
  renomeia_imagem.py
  rotaciona_imagem.py
  converter_png_para_ico.py
  build_exe.bat
  abrir_interface.bat
  requirements.txt
  requirements-dev.txt
  .env.example
```

## Validação

```powershell
python -m py_compile interface.py main.py renomeia_imagem.py rotaciona_imagem.py converter_png_para_ico.py
```

## Próximos Passos

- Solicitar a chave da API na primeira execução.
- Salvar configuração local em `%APPDATA%\StoneTag`.
- Separar builds de teste e distribuição.
