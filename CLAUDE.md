# StoneTag

## Descricao basica do projeto

StoneTag e um aplicativo desktop em Python para processar fotos de etiquetas tecnicas.
O fluxo principal seleciona imagens, corrige automaticamente a orientacao da foto,
usa OCR/visao computacional e a API da LlamaCloud para identificar o codigo da
etiqueta, e salva uma copia da imagem renomeada com esse codigo.

O projeto tem duas formas principais de uso:

- Interface grafica em `interface.py`, feita com PySide6.
- Fluxo antigo por terminal em `main.py`, usando as pastas `imagens/`,
  `rotacionadas/` e `renomeadas/`.

Modulos importantes:

- `rotaciona_imagem.py`: abre a imagem, corrige EXIF, testa rotacoes, usa OCR
  com Tesseract para escolher a melhor orientacao e salva a imagem corrigida.
- `renomeia_imagem.py`: envia a imagem para LlamaCloud, extrai o codigo da
  etiqueta, limpa o nome do arquivo e salva sem sobrescrever arquivos existentes.
- `interface.py`: interface desktop, selecao de fotos, pasta de saida, progresso,
  logs e processamento em thread.
- `build_exe.bat` e `StoneTag.spec`: build Windows com PyInstaller.

Dependencias principais:

- Python 3.11+
- PySide6
- OpenCV
- Pillow
- pytesseract
- llama-cloud
- pydantic
- Tesseract OCR instalado ou empacotado no build
- `.env` com `LLAMA_CLOUD_API_KEY`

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
  `dist/`, `build/`, `imagens/`, `rotacionadas/` e `renomeadas/`, exceto
  arquivos de controle como `.gitkeep` quando existirem.
- Ao mexer no processamento de imagem, valide comportamento real sempre que
  possivel. Passar em `py_compile` nao prova que a deteccao visual esta correta.
- Para erros como "Etiqueta nao encontrada", investigue primeiro o caminho que
  emite a mensagem, a imagem carregada, os scores/contornos/OCR e os thresholds
  usados. Evite checklist generico.
- Para erros de orientacao, confira EXIF, candidatos de rotacao, texto lido no
  topo da imagem e score escolhido antes de alterar a regra.
- Ao mexer na interface, mantenha o fluxo simples: selecionar fotos, escolher
  saida, processar, acompanhar logs/progresso e abrir resultado.
- Ao mexer no build, lembre que empacotar `.env` com chave real nao deve ser
  distribuido publicamente.

Comandos uteis:

```powershell
python -m py_compile interface.py main.py renomeia_imagem.py rotaciona_imagem.py converter_png_para_ico.py
python interface.py
python main.py
pip install -r requirements.txt
```

Quando concluir uma alteracao, diga exatamente quais arquivos foram mudados e
qual validacao foi feita.
