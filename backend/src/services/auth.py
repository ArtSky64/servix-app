from datetime import datetime, timedelta, timezone
from typing import Optional, Literal
from uuid import UUID

import jwt
import bcrypt

class AuthService:
    def __init__(
        self, 
        secret_key: str, 
        algorithm: str = "HS256", 
        access_token_expire_minutes: int = 60 * 24 * 7  # 7 дней по умолчанию
    ):
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.expire_minutes = access_token_expire_minutes

    def create_token(self, user_id: str | UUID, user_type: Literal["user", "operator"]) -> str:
        sub = str(user_id)
        
        now = datetime.now(timezone.utc)
        expire = now + timedelta(minutes=self.expire_minutes)
        
        payload = {
            "sub": sub,
            "role": user_type,
            "iat": now,
            "exp": expire
        }
        
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)

    def decode_token(self, token: str) -> Optional[dict]:
        try:
            payload = jwt.decode(
                token, 
                self.secret_key, 
                algorithms=[self.algorithm]
            )
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
        
    def hash_password(self, password: str) -> str:
        password_bytes = password.encode('utf-8')
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password_bytes, salt)
        return hashed.decode('utf-8')

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        try:
            plain_bytes = plain_password.encode('utf-8')
            hashed_bytes = hashed_password.encode('utf-8')

            return bcrypt.checkpw(plain_bytes, hashed_bytes)
        except Exception:
            return False
