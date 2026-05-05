# StoneTag

StoneTag é uma automação em Python para padronizar fotos de etiquetas técnicas. O pipeline corrige a orientação das imagens, extrai o código da etiqueta com LlamaCloud e salva o resultado com um nome consistente.

## O Que Ele Faz

- Lê imagens da pasta `imagens/`.
- Corrige orientação usando EXIF, OpenCV e OCR local.
- Salva as imagens corrigidas em `rotacionadas/`.
- Extrai o código da etiqueta com LlamaCloud.
- Salva uma cópia renomeada em `renomeadas/`.
- Evita sobrescrever arquivos existentes usando o padrão `nome (2).jpg`.

## Fluxo

```text
imagens/
  -> correção de orientação
rotacionadas/
  -> extração do código
renomeadas/
```

O arquivo `main.py` executa o fluxo completo.

## Requisitos

- Python 3.11+
- Tesseract OCR instalado para rodar via Python
- Chave da API da LlamaCloud

Dependências Python:

```powershell
pip install -r requirements.txt
```

O caminho do Tesseract está definido em `rotaciona_imagem.py`:

```python
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
```

Ajuste esse caminho se o Tesseract estiver instalado em outro local.

## Configuração

Crie um arquivo `.env` na raiz do projeto:

```text
LLAMA_CLOUD_API_KEY=sua_chave_aqui
```

O `.env` não deve ser versionado.

## Como Rodar

Coloque as imagens originais em `imagens/` e execute:

```powershell
python main.py
```

Ao final do processo:

- `rotacionadas/` contém as imagens com orientação corrigida.
- `renomeadas/` contém as imagens finais com o código no nome.

## Interface

Para uso sem terminal durante o desenvolvimento, abra:

```text
abrir_interface.bat
```

A interface permite selecionar fotos, escolher uma pasta de saída, iniciar o processamento e abrir a pasta de resultados. As imagens rotacionadas são geradas em uma pasta temporária interna e não aparecem para o usuário.

## Executável

Para gerar um `.exe`, rode:

```text
build_exe.bat
```

O executável será criado em:

```text
dist/StoneTag.exe
```

O build atual embute o `.env` da raiz do projeto e a pasta local do Tesseract OCR dentro do executável. Isso permite enviar apenas o arquivo `StoneTag.exe` para uso simples.

```text
LLAMA_CLOUD_API_KEY=sua_chave_aqui
```

Não compartilhe esse executável publicamente se ele foi gerado com uma chave real de API.

## Decisões Técnicas

### Orientação

A rotação não é fixa. O script normaliza EXIF, testa rotações possíveis e usa OCR no topo da imagem para escolher a orientação com maior chance de conter a etiqueta legível.

### Extração

A extração do código é feita com LlamaCloud usando um schema Pydantic. Isso força a resposta a seguir uma estrutura previsível, em vez de depender de texto livre.

### Nome do Arquivo

Antes de salvar, o código extraído é limpo para remover caracteres inválidos no Windows. Se já existir um arquivo com o mesmo nome, o projeto cria uma nova cópia com sufixo numérico:

```text
COQ11-38_Box 01-02_0.00-6.10m.jpg
COQ11-38_Box 01-02_0.00-6.10m (2).jpg
```

## Duplicatas

O projeto não sobrescreve arquivos com o mesmo nome final. A deduplicação automática entre fotos parecidas ainda deve ser tratada com cuidado: duas imagens podem parecer quase iguais e ainda conter códigos diferentes.

A regra segura para evoluir essa parte é:

1. Pular automaticamente apenas arquivos idênticos.
2. Usar similaridade visual só como alerta.
3. Confirmar duplicata real pelo código extraído.

## Validação

Para verificar a sintaxe dos scripts:

```powershell
python -m py_compile interface.py main.py rotaciona_imagem.py renomeia_imagem.py
```

Para validar o comportamento real, execute o pipeline com imagens de teste e confira os arquivos gerados em `rotacionadas/` e `renomeadas/`.

## Estrutura

```text
StoneTag/
  interface.py
  abrir_interface.bat
  build_exe.bat
  main.py
  rotaciona_imagem.py
  renomeia_imagem.py
  imagens/
  rotacionadas/
  renomeadas/
```
