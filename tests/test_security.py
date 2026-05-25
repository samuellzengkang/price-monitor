"""安全模块测试"""

import pytest
from src.core.security import hash_password, verify_password, create_token, verify_token

def test_password_hash_and_verify():
    """密码哈希和验证"""
    password = "test123"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("wrong", hashed) is False

def test_jwt_create_and_verify():
    """JWT创建和验证"""
    token = create_token(user_id=1, tenant_id=1)
    assert token is not None
    payload = verify_token(token)
    assert payload is not None
    assert payload["user_id"] == 1
    assert payload["tenant_id"] == 1

def test_jwt_invalid_token():
    """无效Token返回None"""
    payload = verify_token("invalid_token")
    assert payload is None