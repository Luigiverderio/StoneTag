from datetime import datetime

from app.database import Base, SessionLocal, engine
from app.models import Company, Plan, Subscription, User
from app.security import hash_password

TEST_ADMIN_EMAIL = "admin@stonetag.com.br"
LEGACY_TEST_ADMIN_EMAIL = "admin@stonetag.local"
TEST_ADMIN_PASSWORD = "admin123"


def current_period() -> str:
    return datetime.now().strftime("%Y-%m")


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        basic = db.query(Plan).filter(Plan.code == "basic").first()
        if basic is None:
            basic = Plan(code="basic", name="Basico", monthly_image_limit=1000)
            db.add(basic)

        pro = db.query(Plan).filter(Plan.code == "pro").first()
        if pro is None:
            pro = Plan(code="pro", name="Pro", monthly_image_limit=4000)
            db.add(pro)

        enterprise = db.query(Plan).filter(Plan.code == "enterprise").first()
        if enterprise is None:
            enterprise = Plan(code="enterprise", name="Empresarial", monthly_image_limit=40000)
            db.add(enterprise)

        db.flush()

        company = db.query(Company).filter(Company.name == "Cliente Teste").first()
        if company is None:
            company = Company(name="Cliente Teste")
            db.add(company)
            db.flush()

        subscription = db.query(Subscription).filter(Subscription.company_id == company.id).first()
        if subscription is None:
            subscription = Subscription(
                company_id=company.id,
                plan_id=pro.id,
                status="active",
                current_period=current_period(),
            )
            db.add(subscription)

        admin = db.query(User).filter(User.email == TEST_ADMIN_EMAIL).first()
        if admin is None:
            admin = db.query(User).filter(User.email == LEGACY_TEST_ADMIN_EMAIL).first()

        if admin is None:
            admin = User(
                company_id=company.id,
                email=TEST_ADMIN_EMAIL,
                password_hash=hash_password(TEST_ADMIN_PASSWORD),
                name="Admin StoneTag",
                role="admin",
            )
            db.add(admin)
        else:
            admin.company_id = company.id
            admin.email = TEST_ADMIN_EMAIL
            admin.password_hash = hash_password(TEST_ADMIN_PASSWORD)
            admin.name = "Admin StoneTag"
            admin.role = "admin"

        db.commit()
        print("Seed concluido.")
        print(f"Login de teste: {TEST_ADMIN_EMAIL}")
        print(f"Senha de teste: {TEST_ADMIN_PASSWORD}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
