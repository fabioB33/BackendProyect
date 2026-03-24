from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    DATABASE_URL: str
    REDIS_URL: str = "redis://localhost:6379/0"
    ANTHROPIC_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    LLM_PROVIDER: str = "anthropic"  # "anthropic" o "gemini"
    SUPABASE_URL: str
    SUPABASE_SERVICE_KEY: str
    SUPABASE_ANON_KEY: str = ""
    STORAGE_BACKEND: str = "minio"  # "minio" or "supabase"
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "claseyah-files"
    MINIO_SECURE: bool = False
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    MAX_FILE_SIZE_MB: int = 50
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]
    # MercadoPago
    MP_ACCESS_TOKEN: str = ""
    MP_PUBLIC_KEY: str = ""
    MP_WEBHOOK_SECRET: str = ""
    MP_PLAN_ID: str = ""           # ID del plan de suscripción en MP
    MP_PLAN_PRO_AMOUNT: int = 20000
    MP_PLAN_PRO_CURRENCY: str = "ARS"

    class Config:
        env_file = ".env"


settings = Settings()
