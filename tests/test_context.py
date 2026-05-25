"""上下文管理测试"""

import pytest
from src.core.context import get_current_tenant, get_current_user, set_tenant_context, clear_tenant_context
from src.core.models import Tenant, User

def test_context_set_and_get():
    """设置和获取上下文"""
    tenant = Tenant(id=1, name="Test", slug="test")
    user = User(id=1, tenant_id=1, email="test@example.com", password_hash="x")

    set_tenant_context(tenant, user)

    assert get_current_tenant() == tenant
    assert get_current_user() == user

    clear_tenant_context()

    assert get_current_tenant() is None
    assert get_current_user() is None