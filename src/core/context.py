"""租户上下文管理"""

from contextvars import ContextVar
from typing import Optional
from src.core.models import Tenant, User

# ContextVar存储当前请求的租户和用户
_current_tenant: ContextVar[Optional[Tenant]] = ContextVar("current_tenant", default=None)
_current_user: ContextVar[Optional[User]] = ContextVar("current_user", default=None)

def get_current_tenant() -> Optional[Tenant]:
    """获取当前租户"""
    return _current_tenant.get()

def get_current_user() -> Optional[User]:
    """获取当前用户"""
    return _current_user.get()

def set_tenant_context(tenant: Tenant, user: User) -> None:
    """设置租户上下文"""
    _current_tenant.set(tenant)
    _current_user.set(user)

def clear_tenant_context() -> None:
    """清除租户上下文"""
    _current_tenant.set(None)
    _current_user.set(None)