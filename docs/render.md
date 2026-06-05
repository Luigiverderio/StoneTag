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

O `SECRET_KEY` e gerado pelo proprio Render no primeiro deploy.

## Primeiro deploy

O backend cria as tabelas automaticamente quando sobe, por causa de
`Base.metadata.create_all(bind=engine)` em `server/app/main.py`.

Para popular dados iniciais de teste, rode uma vez no Shell do Render:

```bash
python seed.py
```

Esse seed cria um usuario de teste. Nao use essas credenciais como conta final
de producao.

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
