from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User
import httpx
from app.config import settings

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    token = credentials.credentials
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
