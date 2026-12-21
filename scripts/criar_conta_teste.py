"""
Script para criar conta de teste no StoneTag.

Uso:
    python scripts/criar_conta_teste.py

Preencha as variáveis abaixo antes de executar.
Requer: pip install requests
"""

import sys
import requests

# ─── CONFIG ──────────────────────────────────────────────────────────────────
API_URL = "https://stonetag.onrender.com"  # ou "http://127.0.0.1:8000" para local

# Credenciais do admin
ADMIN_EMAIL    = "seu-email-admin@empresa.com"
ADMIN_PASSWORD = "sua-senha-admin"

# Conta de teste a criar
TEST_COMPANY   = "Empresa Teste"
TEST_USER_NAME = "Usuário Teste"
TEST_USER_EMAIL    = "teste@empresa.com"
TEST_USER_PASSWORD = "troque-esta-senha"

# Plano
PLAN_CODE  = "teste_500"
PLAN_NAME  = "Teste 500"
PLAN_LIMIT = 500
# ─────────────────────────────────────────────────────────────────────────────


def step(msg: str) -> None:
    print(f"\n→ {msg}")


def ok(msg: str) -> None:
    print(f"  ✓ {msg}")


def fail(resp: requests.Response) -> None:
    print(f"  ✗ HTTP {resp.status_code}: {resp.text}")
    sys.exit(1)


def main() -> None:
    session = requests.Session()
    session.headers["Content-Type"] = "application/json"

    # 1. Login admin
    step("Autenticando como admin...")
    resp = session.post(f"{API_URL}/auth/login", json={
        "email": ADMIN_EMAIL,
        "password": ADMIN_PASSWORD,
    })
    if resp.status_code != 200:
        fail(resp)
    token = resp.json()["access_token"]
    session.headers["Authorization"] = f"Bearer {token}"
    ok(f"Token obtido")

    # 2. Criar plano de teste (ignora se já existe)
    step(f"Criando plano '{PLAN_NAME}' ({PLAN_LIMIT} imagens/mês)...")
    resp = session.post(f"{API_URL}/admin/plans", json={
        "code": PLAN_CODE,
        "name": PLAN_NAME,
        "monthly_image_limit": PLAN_LIMIT,
        "is_active": True,
    })
    if resp.status_code == 409:
        ok("Plano já existe, buscando ID...")
        plans = session.get(f"{API_URL}/admin/plans").json()
        plan_id = next(p["id"] for p in plans if p["code"] == PLAN_CODE)
    elif resp.status_code == 201:
        plan_id = resp.json()["id"]
        ok(f"Plano criado (id={plan_id})")
    else:
        fail(resp)

    # 3. Criar empresa
    step(f"Criando empresa '{TEST_COMPANY}'...")
    resp = session.post(f"{API_URL}/admin/companies", json={"name": TEST_COMPANY})
    if resp.status_code == 409:
        ok("Empresa já existe, buscando ID...")
        companies = session.get(f"{API_URL}/admin/companies").json()
        company_id = next(c["id"] for c in companies if c["name"].lower() == TEST_COMPANY.lower())
    elif resp.status_code == 201:
        company_id = resp.json()["id"]
        ok(f"Empresa criada (id={company_id})")
    else:
        fail(resp)

    # 4. Associar plano à empresa
    step("Associando plano à empresa...")
    resp = session.patch(
        f"{API_URL}/admin/companies/{company_id}/subscription",
        json={"plan_id": plan_id, "status": "active"},
    )
    if resp.status_code == 200:
        ok("Assinatura configurada")
    else:
        fail(resp)

    # 5. Criar usuário
    step(f"Criando usuário '{TEST_USER_EMAIL}'...")
    resp = session.post(f"{API_URL}/admin/users", json={
        "company_id": company_id,
        "email": TEST_USER_EMAIL,
        "password": TEST_USER_PASSWORD,
        "name": TEST_USER_NAME,
        "role": "user",
        "is_active": True,
    })
    if resp.status_code == 409:
        ok("Usuário já existe")
    elif resp.status_code == 201:
        ok(f"Usuário criado (id={resp.json()['id']})")
    else:
        fail(resp)

    print(f"""
╔═══════════════════════════════════════════╗
║  Conta de teste criada com sucesso!       ║
╠═══════════════════════════════════════════╣
║  Email:  {TEST_USER_EMAIL:<33}║
║  Senha:  {TEST_USER_PASSWORD:<33}║
║  Plano:  {PLAN_NAME:<33}║
║  Limite: {str(PLAN_LIMIT) + " imagens/mês":<33}║
╚═══════════════════════════════════════════╝
""")


if __name__ == "__main__":
    main()
