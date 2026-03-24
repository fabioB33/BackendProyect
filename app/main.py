import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api.routes import files, generate, history, users, templates, plans, feedback

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="ClaseYa API",
    description="API para generación de material educativo con IA",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(files.router, prefix="/api")
app.include_router(generate.router, prefix="/api")
app.include_router(history.router, prefix="/api")
app.include_router(users.router, prefix="/api")
app.include_router(templates.router, prefix="/api")
app.include_router(plans.router, prefix="/api")
app.include_router(feedback.router, prefix="/api")


@app.get("/health")
def health_check():
    return {"status": "ok", "version": "0.1.0"}


@app.on_event("startup")
async def startup_event():
    logger.info("ClaseYa API iniciando...")
    logger.info(f"CORS origins: {settings.CORS_ORIGINS}")
    logger.info(f"Storage backend: {settings.STORAGE_BACKEND}")
