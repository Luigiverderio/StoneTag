from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.bootstrap import bootstrap_database
from app.config import get_settings
from app.database import Base, engine
from app.routes import admin, auth, extract, me, subscription, version


Base.metadata.create_all(bind=engine)
settings = get_settings()
bootstrap_database(settings)

app = FastAPI(
    title="StoneTag API",
    version="0.1.0",
    docs_url="/docs" if settings.enable_api_docs else None,
    redoc_url="/redoc" if settings.enable_api_docs else None,
    openapi_url="/openapi.json" if settings.enable_api_docs else None,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(me.router)
app.include_router(subscription.router)
app.include_router(extract.router)
app.include_router(version.router)
app.include_router(admin.router)


@app.get("/health")
def health():
    return {"ok": True}
