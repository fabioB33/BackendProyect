from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
import httpx
from app.config import settings
from app.core.security import security_service, get_client_ip

security = HTTPBearer()


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    token = credentials.credentials
    ip = get_client_ip(request)

    # Verificar rate limit de auth por IP
    security_service.enforce_rate_limit(ip, "auth_ip")

    # Verify with Supabase
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{settings.SUPABASE_URL}/auth/v1/user",
                headers={
                    "Authorization": f"Bearer {token}",
                    "apikey": settings.SUPABASE_ANON_KEY or settings.SUPABASE_SERVICE_KEY,
                },
            )
        if resp.status_code != 200:
            # Registrar infracción: token inválido → posible credential stuffing
            security_service.record_violation(ip, "invalid_token", auto_block_after=10)
            raise HTTPException(status_code=401, detail="Token inválido")
        user_data = resp.json()
        supabase_id = user_data["id"]
        email = user_data.get("email", "")
    except httpx.RequestError:
        raise HTTPException(
            status_code=503, detail="Error verificando autenticación"
        )

    # Get or create user in DB
    user = db.query(User).filter(User.supabase_id == supabase_id).first()
    if not user:
        user = User(
            email=email,
            nombre=user_data.get("user_metadata", {}).get(
                "full_name", email.split("@")[0]
            ),
            supabase_id=supabase_id,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user
