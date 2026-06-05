# StoneTag

## Descricao basica do projeto

StoneTag e um aplicativo desktop em Python para processar fotos de etiquetas tecnicas.
O fluxo principal seleciona imagens, corrige automaticamente a orientacao da foto,
usa OCR/visao computacional e a API da LlamaCloud para identificar o codigo da
etiqueta, e salva uma copia da imagem renomeada com esse codigo.

O projeto tem duas formas principais de uso durante a migracao:

- Interface grafica em `legacy/pyside_app/main.py`, feita com PySide6.
- Fluxo antigo por terminal em `legacy/pyside_app/terminal.py`, usando as pastas `imagens/`,
  `rotacionadas/` e `renomeadas/`.

Modulos importantes:

- `worker/stonetag_worker/image/rotator.py`: abre a imagem, corrige EXIF, testa rotacoes, usa OCR
  com Tesseract para escolher a melhor orientacao e salva a imagem corrigida.
- `worker/stonetag_worker/files/renamer.py`: limpa o nome do arquivo e salva sem sobrescrever arquivos existentes.
- `server/app/services/llama_cloud.py`: envia a imagem para LlamaCloud e extrai o codigo da etiqueta.
- `legacy/pyside_app/interface.py`: interface desktop, selecao de fotos, pasta de saida, progresso,
  logs e processamento em thread.
- `scripts/build/build_exe.bat` e `scripts/build/StoneTag.spec`: build Windows legado com PyInstaller.

Dependencias principais:

- Python 3.11+
- PySide6
- OpenCV
- Pillow
- pytesseract
- llama-cloud
- pydantic
- Tesseract OCR instalado ou empacotado no build
- `server/.env` com `LLAMA_CLOUD_API_KEY`

## Instrucoes para Claude

Voce esta trabalhando no projeto StoneTag. Responda em portugues do Brasil,
de forma direta e pratica. Antes de sugerir ou alterar codigo, leia os arquivos
relevantes e explique a causa real do problema com base no codigo atual.

Regras de manutencao:

- Preserve a estrutura simples do projeto. Evite refatoracoes grandes sem
  necessidade clara.
- Prefira mudancas pequenas e faceis de entender.
- Nao exponha, copie ou publique chaves reais da API da LlamaCloud.
- Nao versionar imagens geradas, arquivos de build, executaveis ou conteudo de
  `dist/`, `build/`, `imagens/`, `rotacionadas/` e `renomeadas/`.
- Ao mexer no processamento de imagem, valide comportamento real sempre que
  possivel. Passar em `py_compile` nao prova que a deteccao visual esta correta.
- Para erros como "Etiqueta nao encontrada", investigue primeiro o caminho que
  emite a mensagem, a imagem carregada, os scores/contornos/OCR e os thresholds
  usados. Evite checklist generico.
- Para erros de orientacao, confira EXIF, candidatos de rotacao, texto lido no
  topo da imagem e score escolhido antes de alterar a regra.
- Ao mexer na interface, mantenha o fluxo simples: selecionar fotos, escolher
  saida, processar, acompanhar logs/progresso e abrir resultado.
- Ao mexer no build, nao embuta `.env` com chave real no executavel desktop.

Comandos uteis:

```powershell
.\.venv\Scripts\python.exe -m py_compile legacy/pyside_app/main.py legacy/pyside_app/interface.py worker/stonetag_worker/main.py worker/stonetag_worker/pipeline.py server/app/main.py scripts/build/converter_png_para_ico.py
.\.venv\Scripts\python.exe legacy/pyside_app/main.py
.\scripts\dev\iniciar_backend.bat
.\.venv\Scripts\python.exe legacy/pyside_app/terminal.py
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Quando concluir uma alteracao, diga exatamente quais arquivos foram mudados e
qual validacao foi feita.
