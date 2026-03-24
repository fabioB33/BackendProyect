"""
Seguridad centralizada: rate limiting por usuario/IP y lista negra en Redis.

Flujo:
  1. Cada request pasa por el middleware check_blacklist.
  2. Los endpoints sensibles usan los decoradores de slowapi (límite por IP).
  3. Las rutas autenticadas usan check_user_rate_limit() por user_id.
  4. record_violation() acumula infracciones; al superar el umbral auto-bloquea.
"""

import time
import logging
import redis as redis_lib
from typing import Tuple
from fastapi import Request, HTTPException
from app.config import settings

logger = logging.getLogger(__name__)

# TTLs y umbrales configurables
BLACKLIST_TTL_SECONDS = 24 * 3600          # 24 horas de bloqueo automático
VIOLATION_WINDOW_SECONDS = 3600            # ventana de 1 h para contar infracciones
AUTO_BLOCK_AFTER_VIOLATIONS = 10           # infracciones antes de bloqueo automático

# Límites por ventana deslizante (ventana, máx requests)
RATE_LIMITS = {
    "generate":      (60,  10),   # 10 generaciones/min por usuario
    "upload":        (60,  20),   # 20 uploads/min por usuario
    "auth_ip":       (60,  15),   # 15 intentos de auth/min por IP
    "global_ip":     (60, 120),   # 120 req/min por IP (anti-scraping)
}


class SecurityService:
    def __init__(self) -> None:
        self._redis: redis_lib.Redis | None = None

    @property
    def redis(self) -> redis_lib.Redis:
        if self._redis is None:
            self._redis = redis_lib.from_url(
                settings.REDIS_URL, decode_responses=True, socket_connect_timeout=2
            )
        return self._redis

    # ------------------------------------------------------------------ #
    #  Lista negra                                                         #
    # ------------------------------------------------------------------ #

    def is_blacklisted(self, identifier: str) -> bool:
        """Devuelve True si la IP o user_id está bloqueada."""
        try:
            return bool(self.redis.exists(f"blacklist:{identifier}"))
        except Exception:
            return False  # En caso de error Redis, no bloquear

    def blacklist(self, identifier: str, reason: str, ttl: int = BLACKLIST_TTL_SECONDS) -> None:
        """Agrega a la lista negra con TTL."""
        try:
            self.redis.setex(f"blacklist:{identifier}", ttl, reason)
            logger.warning("BLACKLIST | id=%s | reason=%s | ttl=%ds", identifier, reason, ttl)
        except Exception as e:
            logger.error("Error agregando a blacklist: %s", e)

    def remove_from_blacklist(self, identifier: str) -> None:
        try:
            self.redis.delete(f"blacklist:{identifier}")
            logger.info("BLACKLIST REMOVED | id=%s", identifier)
        except Exception as e:
            logger.error("Error removiendo de blacklist: %s", e)

    def get_blacklist_reason(self, identifier: str) -> str | None:
        try:
            return self.redis.get(f"blacklist:{identifier}")
        except Exception:
            return None

    # ------------------------------------------------------------------ #
    #  Rate limiting (ventana deslizante con sorted set de Redis)         #
    # ------------------------------------------------------------------ #

    def check_rate_limit(
        self, identifier: str, limit_key: str
    ) -> Tuple[bool, int]:
        """
        Verifica el rate limit para un identificador dado.
        Retorna (permitido, requests_restantes).
        """
        window_seconds, max_requests = RATE_LIMITS[limit_key]
        key = f"rl:{limit_key}:{identifier}"
        now = time.time()
        window_start = now - window_seconds

        try:
            pipe = self.redis.pipeline()
            # Borrar entradas fuera de la ventana
            pipe.zremrangebyscore(key, 0, window_start)
            # Agregar el request actual (score = timestamp)
            pipe.zadd(key, {f"{now:.6f}": now})
            # Contar requests en la ventana
            pipe.zcard(key)
            # Expirar la clave para limpiar Redis
            pipe.expire(key, window_seconds + 5)
            results = pipe.execute()
            count = results[2]
        except Exception:
            # Si Redis falla, permitir el request (fail open)
            return True, max_requests

        allowed = count <= max_requests
        remaining = max(0, max_requests - count)
        return allowed, remaining

    def enforce_rate_limit(self, identifier: str, limit_key: str) -> None:
        """Lanza HTTP 429 si se supera el rate limit."""
        allowed, remaining = self.check_rate_limit(identifier, limit_key)
        if not allowed:
            window, max_req = RATE_LIMITS[limit_key]
            raise HTTPException(
                status_code=429,
                detail={
                    "error": "rate_limit_exceeded",
                    "message": f"Demasiadas solicitudes. Límite: {max_req} por {window}s.",
                    "retry_after": window,
                },
                headers={"Retry-After": str(window)},
            )

    # ------------------------------------------------------------------ #
    #  Registro de infracciones (acumulación → auto-bloqueo)              #
    # ------------------------------------------------------------------ #

    def record_violation(
        self,
        identifier: str,
        violation_type: str,
        auto_block_after: int = AUTO_BLOCK_AFTER_VIOLATIONS,
        block_ttl: int = BLACKLIST_TTL_SECONDS,
    ) -> int:
        """
        Registra una infracción para el identificador.
        Retorna el total de infracciones en la ventana.
        Si supera auto_block_after, lo bloquea automáticamente.
        """
        key = f"violations:{identifier}:{violation_type}"
        try:
            count = self.redis.incr(key)
            self.redis.expire(key, VIOLATION_WINDOW_SECONDS)
            if count >= auto_block_after:
                self.blacklist(
                    identifier,
                    f"Auto-bloqueado: {violation_type} ({count} infracciones en 1h)",
                    block_ttl,
                )
            return count
        except Exception as e:
            logger.error("Error registrando infracción: %s", e)
            return 0


security_service = SecurityService()


# ------------------------------------------------------------------ #
#  Helpers para usar en routes                                        #
# ------------------------------------------------------------------ #

def get_client_ip(request: Request) -> str:
    """Extrae la IP real considerando proxies."""
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()
    return request.client.host if request.client else "unknown"


async def check_blacklist_middleware(request: Request, call_next):
    """
    Middleware que bloquea IPs en lista negra antes de procesar el request.
    Agregar a main.py con: app.middleware("http")(check_blacklist_middleware)
    """
    ip = get_client_ip(request)
    if security_service.is_blacklisted(ip):
        reason = security_service.get_blacklist_reason(ip) or "bloqueada"
        raise HTTPException(
            status_code=403,
            detail={"error": "ip_blacklisted", "message": f"IP {reason}."},
        )
    response = await call_next(request)
    return response
