"""模型定义测试"""

import pytest
from sqlalchemy import inspect
from src.core.models import Tenant, User
from src.models.base import Base

def test_tenant_model_columns():
    """验证Tenant模型字段"""
    mapper = inspect(Tenant)
    columns = [c.key for c in mapper.columns]
    assert "id" in columns
    assert "name" in columns
    assert "slug" in columns
    assert "config" in columns
    assert "is_active" in columns

def test_user_model_columns():
    """验证User模型字段"""
    mapper = inspect(User)
    columns = [c.key for c in mapper.columns]
    assert "id" in columns
    assert "tenant_id" in columns
    assert "email" in columns
    assert "password_hash" in columns
    assert "role" in columns

def test_user_tenant_relationship():
    """验证User-Tenant关联"""
    mapper = inspect(User)
    rels = [r.key for r in mapper.relationships]
    assert "tenant" in rels