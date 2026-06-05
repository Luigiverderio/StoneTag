# StoneTag Desktop

Frontend React + Vite + TypeScript preparado para Tauri.

## Rodar em desenvolvimento

```powershell
cd desktop
npm install
npm run dev
```

## Build web

```powershell
cd desktop
npm run build
```

## Build Tauri

```powershell
cd desktop
npm run tauri:build
```

O frontend atual ja conversa com o FastAPI para login, conta, assinatura, versao
e extracao. A ponte Tauri com o worker Python local ainda precisa ser conectada
para orientacao, renomeacao e salvamento local no fluxo final.
