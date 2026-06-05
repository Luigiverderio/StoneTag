# StoneTag Server

API FastAPI responsavel por autenticacao, assinatura, cota, uso e extracao via
LlamaCloud.

## Rodar localmente

Pelo script na raiz:

```powershell
.\scripts\dev\iniciar_backend.bat
```

Ou manualmente:

```powershell
cd server
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Seed local

```powershell
cd server
..\.venv\Scripts\python.exe seed.py
```

As configuracoes reais do backend ficam em `server/.env`. Nao coloque esse
arquivo no Git.
