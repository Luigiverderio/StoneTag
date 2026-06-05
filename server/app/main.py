from fastapi import FastAPI

from app.database import Base, engine
from app.routes import auth, extract, me, subscription, version


Base.metadata.create_all(bind=engine)

app = FastAPI(title="StoneTag API", version="0.1.0")

app.include_router(auth.router)
app.include_router(me.router)
app.include_router(subscription.router)
app.include_router(extract.router)
app.include_router(version.router)


@app.get("/health")
def health():
    return {"ok": True}
