"""安全模块 - 密码哈希 + JWT"""

from passlib.context import CryptContext
from jose import jwt, JWTError
from datetime import datetime, timedelta
from typing import Optional

from src.config import config

# 密码哈希
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """哈希密码"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return pwd_context.verify(plain_password, hashed_password)


# JWT配置（从环境变量读取，启动时fail fast）
JWT_SECRET = config.auth.JWT_SECRET
JWT_ALGORITHM = config.auth.JWT_ALGORITHM
JWT_EXPIRE_HOURS = config.auth.JWT_EXPIRE_HOURS


def create_token(user_id: int, tenant_id: int) -> str:
    """生成JWT Token"""
    payload = {
        "user_id": user_id,
        "tenant_id": tenant_id,
        "exp": datetime.utcnow() + timedelta(hours=JWT_EXPIRE_HOURS),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def verify_token(token: str) -> Optional[dict]:
    """验证Token，返回payload或None"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except JWTError:
        return None