# StoneTag Admin

Painel web simples para gerenciar empresas, usuarios, planos, assinaturas e uso
mensal do StoneTag.

## Rodar localmente

```powershell
cd admin
npm install
npm run dev
```

Por padrao, o painel usa `http://127.0.0.1:8000` como API. Para apontar para o
Render, crie `admin/.env` baseado em `.env.example`:

```env
VITE_STONETAG_API_URL=https://SEU-SERVICO.onrender.com
```

## Build

```powershell
cd admin
npm run build
```

Somente usuarios com `role = "admin"` conseguem acessar as rotas `/admin`.
