"""FastAPI依赖注入"""

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import Optional

from src.infrastructure.db.session import get_db
from src.infrastructure.db.repositories.user_repo import UserRepository
from src.infrastructure.db.repositories.tenant_repo import TenantRepository
from src.core.security import verify_token
from src.core.models import User, Tenant
from src.core.context import set_tenant_context

security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """从JWT获取当前用户"""
    payload = verify_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user_repo = UserRepository(db)
    user = user_repo.get_by_id(payload["user_id"])

    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")

    # 获取租户
    tenant_repo = TenantRepository(db)
    tenant = tenant_repo.get_by_id(user.tenant_id)
    if not tenant or not tenant.is_active:
        raise HTTPException(status_code=401, detail="Tenant not found or inactive")

    # 设置上下文
    set_tenant_context(tenant, user)

    return user

async def get_current_tenant(
    user: User = Depends(get_current_user)
) -> Tenant:
    """获取当前租户"""
    from src.core.context import get_current_tenant as _get_tenant
    tenant = _get_tenant()
    if not tenant:
        raise HTTPException(status_code=500, detail="Tenant context not set")
    return tenant

async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """可选认证（用于公开API）"""
    if not credentials:
        return None

    payload = verify_token(credentials.credentials)
    if not payload:
        return None

    user_repo = UserRepository(db)
    return user_repo.get_by_id(payload["user_id"])