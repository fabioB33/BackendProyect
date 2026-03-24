import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from app.config import settings
from app.api.routes import files, generate, history, users, templates, plans, feedback
from app.core.security import check_blacklist_middleware, security_service, get_client_ip

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Rate limiter global por IP (para endpoints públicos)
limiter = Limiter(key_func=get_remote_address, default_limits=["200/minute"])

app = FastAPI(
    title="ClaseYa API",
    description="API para generación de material educativo con IA",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Slowapi state
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Middleware: lista negra de IPs (va antes de CORS)
app.middleware("http")(check_blacklist_middleware)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Slowapi middleware
app.add_middleware(SlowAPIMiddleware)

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
