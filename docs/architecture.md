# Arquitetura StoneTag

## Responsabilidades

- `desktop/`: interface React/Tauri futura. Seleciona arquivos, exibe conta,
  plano, progresso e logs. Nao executa OCR diretamente.
- `worker/`: processo Python local. Corrige orientacao, executa OCR local,
  chama o servidor para resolver o codigo e salva a imagem renomeada.
- `server/`: FastAPI remoto. Controla autenticacao, assinatura, limite de uso,
  registro de consumo e acesso a LlamaCloud.
- `shared/`: contratos, OpenAPI, tipos gerados e constantes.
- `legacy/pyside_app/`: PySide6 e fluxo de terminal antigos mantidos durante a migracao.

## Fluxo Atual Preservado

Enquanto o Tauri nao esta pronto, `.\.venv\Scripts\python.exe legacy\pyside_app\main.py`
abre a UI PySide6 legada. O backend local sobe com
`.\scripts\dev\iniciar_backend.bat`. O fluxo antigo por terminal continua em
`.\.venv\Scripts\python.exe legacy\pyside_app\terminal.py`.

O frontend React em `desktop/` ja pode rodar com `.\scripts\dev\iniciar_frontend.bat`
e validar login, plano e layout contra o FastAPI local.

## Fluxo Alvo

```text
desktop React/Tauri
  -> worker Python sidecar via JSON Lines
  -> server FastAPI via HTTP Bearer token
  -> worker salva arquivo final
  -> desktop renderiza eventos de progresso
```

## Protocolo Worker

O worker le mensagens JSON Lines em `stdin` e escreve eventos JSON Lines em
`stdout`.

Mensagem atual:

```json
{
  "type": "process_images",
  "images": ["C:/caminho/foto.jpg"],
  "output_dir": "C:/saida",
  "server_url": "http://127.0.0.1:8000",
  "access_token": "token"
}
```

Eventos atuais:

- `image_started`
- `orientation_done`
- `ocr_done`
- `server_resolved`
- `renamed`
- `error`
- `done`

## Regras De Seguranca

- A chave da LlamaCloud fica apenas no `server/`.
- O token do usuario deve ficar em memoria no desktop e ser repassado ao worker
  apenas durante o processamento.
- O worker nao decide plano, limite ou licenca.

## Runtime Local

As pastas `imagens/`, `rotacionadas/` e `renomeadas/` sao runtime local. Elas
podem existir na maquina do desenvolvedor, mas nao fazem parte da estrutura de
codigo-fonte versionada.
