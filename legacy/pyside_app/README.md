# StoneTag PySide6 Legacy App

Esta pasta preserva a interface desktop PySide6 durante a migracao para a
arquitetura monorepo e para o futuro desktop React/Tauri.

## Rodar

```powershell
.\.venv\Scripts\python.exe legacy\pyside_app\main.py
```

O app usa o worker Python para orientacao/renomeacao local e o FastAPI em
`server/` para login, plano, cota e extracao.
