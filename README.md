# StoneTag

StoneTag e um produto desktop para processar fotos de etiquetas tecnicas de
pedras. A estrutura agora esta preparada como monorepo para separar interface,
worker local e servidor remoto.

## Estrutura

```text
StoneTag/
  assets/      logos, icones e imagens de referencia
  desktop/     futuro app React + Vite + TypeScript + Tailwind + Tauri
  worker/      OCR local, orientacao, renomeacao e protocolo JSON Lines
  server/      FastAPI para auth, assinatura, cota, uso e LlamaCloud
  shared/      contratos, OpenAPI, constantes e tipos gerados
  scripts/     build, release e utilitarios
  docs/        arquitetura e documentacao tecnica
  legacy/      PySide6 e fluxo antigo por terminal
```

## Rodar API

Pelo script:

```powershell
.\scripts\dev\iniciar_backend.bat
```

Ou manualmente:

```powershell
cd server
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Rodar Interface Legada

Enquanto o desktop React/Tauri nao esta pronto, a interface PySide6 legada roda
pelo entrypoint proprio:

```powershell
.\.venv\Scripts\python.exe legacy\pyside_app\main.py
```

Ou pelo script:

```powershell
scripts\dev\abrir_interface.bat
```

O fluxo antigo por terminal foi preservado em:

```powershell
.\.venv\Scripts\python.exe legacy\pyside_app\terminal.py
```

## Rodar Frontend React

```powershell
.\scripts\dev\iniciar_frontend.bat
```

O frontend usa `http://127.0.0.1:8000` por padrao. Para trocar a URL em
desenvolvimento, use `VITE_STONETAG_API_URL`.

## Deploy da API no Render

O backend FastAPI pode ser publicado no Render usando o `render.yaml` da raiz.
Para producao, use um PostgreSQL externo no Neon e configure a connection string
em `DATABASE_URL` no painel do Render.

Veja o passo a passo em `docs/render.md`.

## Worker Local

O worker fica em `worker/stonetag_worker/`. Ele deve ser chamado pelo futuro
desktop Tauri como sidecar e se comunica por JSON Lines em `stdin/stdout`.

Exemplo de execucao manual:

```powershell
cd worker
..\.venv\Scripts\python.exe -m stonetag_worker.main
```

Use `docs/architecture.md` para o contrato de mensagens.

## Dependencias

Para desenvolvimento local legado completo:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Para subsistemas novos, prefira:

```powershell
.\.venv\Scripts\python.exe -m pip install -r server/requirements.txt
.\.venv\Scripts\python.exe -m pip install -r worker/requirements.txt
```

## Build Windows Legado

```bat
scripts\build\build_exe.bat
```

Esse build ainda usa PyInstaller/PySide6. O build Tauri sera criado em uma etapa
posterior.

O executavel legado nao embute `.env`. Para funcionar com login, plano e
extracao, o backend precisa estar rodando e configurado em `server/.env`.

## Build Desktop React/Tauri

Build web do frontend:

```powershell
.\scripts\build\build_desktop_web.bat
```

Build Tauri:

```powershell
.\scripts\build\build_tauri.bat
```

O build Tauri ainda esta preparado como base inicial. A ponte Tauri para o
worker Python local entra na proxima etapa.

## Seguranca

- Nao versionar `.env` real.
- O `.env` real do backend fica em `server/.env`.
- A chave da LlamaCloud deve ficar apenas no backend.
- O `worker/` nao deve guardar token nem chave sensivel em disco.
- `imagens/`, `rotacionadas/`, `renomeadas/`, `build/`, `dist/`, `.db` e `.env` ficam fora do git.
