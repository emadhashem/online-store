from datetime import datetime, timedelta, timezone
from typing import Optional, Annotated
from jose import jwt, JWTError
import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import select
from database.async_config import async_db_dependency
from database.models import Users
from common.settings import get_settings

settings = get_settings()
class PasswordHasher:
    @staticmethod
    def hash_password(password: str) -> str:
        pwd_bytes = password.encode('utf-8')
        salt = bcrypt.gensalt()
        hashed_password = bcrypt.hashpw(pwd_bytes, salt)
        return hashed_password.decode('utf-8')

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        password_byte_enc = plain_password.encode('utf-8')
        hashed_password_enc = hashed_password.encode('utf-8')
        return bcrypt.checkpw(password_byte_enc, hashed_password_enc)

class TokenManager:
    def __init__(
        self,
    ):
        self.secret_key = settings.JWT_SECRET_KEY
        self.algorithm = settings.JWT_ALGORITHM
        self.expire_minutes = settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES

    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None) -> str:
        to_encode = data.copy()
        to_encode.update({"type": "access"})
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(minutes=self.expire_minutes)
        to_encode.update({"exp": expire})
        return jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)

    def decode_access_token(self, token: str) -> dict:
        # jwt.decode verifies the signature AND the exp claim, raising JWTError
        # (or ExpiredSignatureError, a subclass) on any problem.
        return jwt.decode(token, self.secret_key, algorithms=[self.algorithm])


token_manager_dependency = Annotated[TokenManager, Depends(TokenManager)]


# --- Auth dependency: verify the access token and load the current user ---
# HTTPBearer pulls the token out of the "Authorization: Bearer <token>" header.
bearer_scheme = HTTPBearer()


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
    db: async_db_dependency,
    token_manager: token_manager_dependency,
) -> Users:
    invalid = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = token_manager.decode_access_token(credentials.credentials)
    except JWTError:
        raise invalid

    # Reject anything that isn't an access token (defense in depth).
    if payload.get("type") != "access":
        raise invalid

    user_id = payload.get("id")
    if user_id is None:
        raise invalid

    user = (await db.execute(select(Users).where(Users.id == user_id))).scalar_one_or_none()
    if user is None:
        raise invalid
    return user


current_user_dependency = Annotated[Users, Depends(get_current_user)]


async def require_admin(current_user : current_user_dependency) -> Users:
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this resource",
        )
    return current_user


require_admin_dependency = Annotated[Users, Depends(require_admin)]