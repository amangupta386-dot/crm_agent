from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth import seed_demo_users
from app.config import settings
from app.database import Base, SessionLocal, engine
from app.routers import ai, auth, customers, notes, timeline


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_demo_users(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.app_name,
    description="AI-powered Mini CRM for sales executives",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(customers.router)
app.include_router(notes.router)
app.include_router(timeline.router)
app.include_router(ai.router)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "app": settings.app_name,
        "llm_configured": bool(settings.effective_llm_api_key),
        "llm_model": settings.effective_llm_model,
        "llm_base_url": settings.llm_base_url,
    }
