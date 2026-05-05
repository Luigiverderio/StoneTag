# StoneTag

StoneTag é uma aplicação desktop em Python para processar fotos de etiquetas técnicas, corrigir a orientação da imagem, extrair o código da etiqueta e salvar uma cópia renomeada com um padrão consistente.

O projeto nasceu para reduzir trabalho manual em lotes de fotos, especialmente quando há muitas imagens parecidas, nomes inconsistentes ou etiquetas fotografadas em orientações diferentes.

## Status

Alpha funcional.

O sistema já executa o fluxo principal, possui interface gráfica e pode ser empacotado como executável para Windows. Ainda existem pontos planejados para evolução, principalmente a configuração da chave de API pelo próprio usuário na primeira execução.

## Funcionalidades

- Seleção de múltiplas imagens pela interface.
- Correção automática de orientação usando EXIF, OpenCV e OCR local.
- Extração do código da etiqueta com LlamaCloud.
- Renomeação do arquivo final com base no código extraído.
- Prevenção de sobrescrita usando o padrão `nome (2).jpg`.
- Detecção de códigos já processados durante o mesmo lote.
- Barra de progresso com contador de imagens processadas.
- Geração de executável Windows com PyInstaller.
- Ícone personalizado para o aplicativo.

## Fluxo

```text
fotos selecionadas
  -> correção de orientação
  -> extração do código da etiqueta
  -> limpeza do nome do arquivo
  -> cópia renomeada na pasta de saída
```

Na interface, as imagens rotacionadas são geradas em uma pasta temporária interna. A pessoa usando o sistema vê apenas a pasta final com as imagens renomeadas.

## Requisitos

- Python 3.11 ou superior
- Tesseract OCR
- Chave da API da LlamaCloud

Dependências Python:

```powershell
pip install -r requirements.txt
```

Para gerar o executável:

```powershell
pip install -r requirements-dev.txt
```

## Configuração

Crie um arquivo `.env` na raiz do projeto:

```env
LLAMA_CLOUD_API_KEY=sua_chave_aqui
```

O arquivo `.env` não deve ser versionado. Use o `.env.example` apenas como referência.

## Como Usar

Para abrir a interface durante o desenvolvimento:

```bat
abrir_interface.bat
```

Na interface:

1. Selecione as fotos.
2. Escolha a pasta de saída.
3. Inicie o processamento.
4. Aguarde a barra de progresso chegar ao fim.
5. Abra a pasta de resultado pela própria interface.

## Uso Pelo Terminal

O fluxo também pode ser executado por terminal:

```powershell
python main.py
```

Nesse modo, o projeto usa as pastas locais:

```text
imagens/
rotacionadas/
renomeadas/
```

## Executável

Para gerar o `.exe`:

```bat
build_exe.bat
```

O arquivo final é criado em:

```text
dist/StoneTag.exe
```

O build atual inclui:

- aplicação PySide6;
- Tesseract OCR local;
- ícone personalizado;
- arquivo `.env` da máquina usada no build.

## Segurança da Chave

Hoje, o executável é gerado com o `.env` embutido. Isso facilita enviar um único arquivo para teste, mas significa que a chave usada no build acompanha o `.exe`.

Esse modelo é aceitável apenas para teste controlado. Não é adequado para distribuição pública.

A evolução correta é:

1. O aplicativo abrir sem chave embutida.
2. Na primeira execução, pedir a chave da API.
3. Salvar essa chave localmente no computador do usuário.
4. Reutilizar a chave nas próximas execuções.

No Windows, um local adequado para isso seria:

```text
%APPDATA%\StoneTag\.env
```

Com esse modelo, cada pessoa usa a própria chave, e o executável deixa de carregar segredo interno.

## Decisões Técnicas

### Orientação

A correção de orientação não depende de uma rotação fixa. O sistema normaliza metadados EXIF, avalia rotações possíveis e usa OCR no topo da imagem para escolher a posição mais provável da etiqueta.

### Extração

A extração do código usa LlamaCloud com schema Pydantic. Isso reduz ambiguidade porque a resposta esperada precisa seguir uma estrutura conhecida:

```text
codigo
```

### Renomeação

Antes de salvar, o código extraído é limpo para remover caracteres inválidos no Windows. Se já existir um arquivo com o mesmo nome, o sistema cria uma nova cópia:

```text
COQ11-38_Box 01-02_0.00-6.10m.jpg
COQ11-38_Box 01-02_0.00-6.10m (2).jpg
```

Durante o mesmo lote, se o código já foi processado, o sistema evita salvar outra cópia.

## Limitações Atuais

- A qualidade da extração depende da foto e da legibilidade da etiqueta.
- Fotos muito parecidas podem precisar de validação pelo código extraído, não apenas pela aparência.
- O executável atual ainda embute a chave do `.env`.
- A configuração da chave na primeira execução ainda não foi implementada.

## Estrutura

```text
StoneTag/
  assets/
    icone.ico
  interface.py
  main.py
  renomeia_imagem.py
  rotaciona_imagem.py
  converter_png_para_ico.py
  abrir_interface.bat
  build_exe.bat
  requirements.txt
  requirements-dev.txt
  .env.example
```

## Validação

Para verificar a sintaxe dos principais scripts:

```powershell
python -m py_compile interface.py main.py renomeia_imagem.py rotaciona_imagem.py converter_png_para_ico.py
```

Para validar o comportamento real, execute o sistema com um lote pequeno de imagens e confira os arquivos gerados na pasta de saída.
