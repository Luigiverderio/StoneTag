# Deploy no Render com Neon

Este projeto deve subir no Render como um Web Service Python apontando para o
backend em `server/`. O banco de producao fica no Neon e entra no Render pela
variavel `DATABASE_URL`.

## Antes do deploy

1. Crie um projeto no Neon.
2. Copie a connection string do Neon no formato `postgresql://...`.
3. Garanta que a URL tenha SSL habilitado, normalmente com `?sslmode=require`.
4. Nao salve essa URL em arquivo versionado.

## Configuracao no Render

Use o `render.yaml` da raiz do repositorio como Blueprint.

O servico criado deve usar:

- Root directory: `server`
- Build command: `pip install -r requirements.txt`
- Start command: `python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health check path: `/health`

Preencha no dashboard do Render as variaveis marcadas como segredo:

- `DATABASE_URL`: connection string do Neon.
- `LLAMA_CLOUD_API_KEY`: chave real da LlamaCloud.
- `BOOTSTRAP_ADMIN_EMAIL`: email do primeiro admin.
- `BOOTSTRAP_ADMIN_PASSWORD`: senha temporaria forte para o primeiro admin.

O `SECRET_KEY` e gerado pelo proprio Render no primeiro deploy.
Enquanto `ENABLE_API_DOCS=true`, `/docs`, `/redoc` e `/openapi.json` ficam
publicos. Troque para `false` quando quiser fechar a documentacao da API.

## Primeiro deploy

O backend cria as tabelas, os planos e o primeiro admin automaticamente quando
sobe. Depois que conseguir entrar com o admin, remova `BOOTSTRAP_ADMIN_PASSWORD`
do ambiente do Render ou troque por uma senha inutilizada.

## Teste rapido

Depois que o deploy terminar, abra:

```text
https://SEU-SERVICO.onrender.com/health
```

A resposta esperada e:

```json
{"ok":true}
```

No app desktop/web, a URL da API deve apontar para:

```text
https://SEU-SERVICO.onrender.com
```
