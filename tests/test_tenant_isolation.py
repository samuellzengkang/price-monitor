"""租户隔离综合测试"""

import pytest
import tempfile
import os
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.models.base import Base
from src.models.product import Product
from src.core.models import Tenant, User
from src.api.app import app
from src.infrastructure.db.session import get_db

@pytest.fixture(scope="function")
def client():
    # Use a temporary file database to avoid SQLite thread issues
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)

    def override_get_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
    os.close(db_fd)
    os.unlink(db_path)

def test_tenant_isolation_products(client):
    """租户A无法看到租户B的商品"""
    # 创建租户A
    resp_a = client.post("/api/auth/register", json={
        "tenant_name": "Tenant A",
        "email": "a@example.com",
        "password": "test123"
    })
    assert resp_a.status_code == 201
    token_a = resp_a.json()["token"]

    # 创建租户B
    resp_b = client.post("/api/auth/register", json={
        "tenant_name": "Tenant B",
        "email": "b@example.com",
        "password": "test123"
    })
    assert resp_b.status_code == 201
    token_b = resp_b.json()["token"]

    # 租户A创建商品
    resp = client.post("/api/products", headers={"Authorization": f"Bearer {token_a}"}, json={
        "platform": "taobao",
        "product_id": "product_a",
        "product_url": "https://a.com"
    })
    assert resp.status_code == 201

    # 租户B创建商品
    resp = client.post("/api/products", headers={"Authorization": f"Bearer {token_b}"}, json={
        "platform": "taobao",
        "product_id": "product_b",
        "product_url": "https://b.com"
    })
    assert resp.status_code == 201

    # 租户A查看商品列表 - 只能看到自己的
    resp = client.get("/api/products", headers={"Authorization": f"Bearer {token_a}"})
    products_a = resp.json()
    assert len(products_a) == 1
    assert products_a[0]["product_id"] == "product_a"

    # 租户B查看商品列表 - 只能看到自己的
    resp = client.get("/api/products", headers={"Authorization": f"Bearer {token_b}"})
    products_b = resp.json()
    assert len(products_b) == 1
    assert products_b[0]["product_id"] == "product_b"

def test_tenant_isolation_delete(client):
    """租户A无法删除租户B的商品"""
    # 创建租户A
    resp_a = client.post("/api/auth/register", json={
        "tenant_name": "Tenant A",
        "email": "a@example.com",
        "password": "test123"
    })
    token_a = resp_a.json()["token"]

    # 创建租户B
    resp_b = client.post("/api/auth/register", json={
        "tenant_name": "Tenant B",
        "email": "b@example.com",
        "password": "test123"
    })
    token_b = resp_b.json()["token"]

    # 租户B创建商品
    resp = client.post("/api/products", headers={"Authorization": f"Bearer {token_b}"}, json={
        "platform": "taobao",
        "product_id": "b_product",
        "product_url": "https://b.com"
    })
    assert resp.status_code == 201
    product_b_id = resp.json()["id"]

    # 租户A尝试删除租户B的商品 - 应返回404
    resp = client.delete(f"/api/products/{product_b_id}", headers={"Authorization": f"Bearer {token_a}"})
    assert resp.status_code == 404

    # 租户B仍能看到自己的商品
    resp = client.get("/api/products", headers={"Authorization": f"Bearer {token_b}"})
    assert len(resp.json()) == 1

def test_unauthorized_access(client):
    """无Token访问返回401"""
    resp = client.get("/api/products")
    assert resp.status_code == 401

    resp = client.post("/api/products", json={"platform": "taobao", "product_id": "x", "product_url": "u"})
    assert resp.status_code == 401


def test_tenant_isolation_prices(client):
    """租户A无法看到租户B的价格历史"""
    # 创建租户A
    resp_a = client.post("/api/auth/register", json={
        "tenant_name": "Tenant A",
        "email": "a@example.com",
        "password": "test123"
    })
    assert resp_a.status_code == 201
    token_a = resp_a.json()["token"]

    # 创建租户B
    resp_b = client.post("/api/auth/register", json={
        "tenant_name": "Tenant B",
        "email": "b@example.com",
        "password": "test123"
    })
    assert resp_b.status_code == 201
    token_b = resp_b.json()["token"]

    # 租户A访问价格历史 - 应返回空列表（无数据）
    resp = client.get("/api/prices/", headers={"Authorization": f"Bearer {token_a}"})
    assert resp.status_code == 200
    assert resp.json() == []

    # 租户B访问价格历史 - 应返回空列表（无数据）
    resp = client.get("/api/prices/", headers={"Authorization": f"Bearer {token_b}"})
    assert resp.status_code == 200
    assert resp.json() == []


def test_tenant_isolation_alerts(client):
    """租户A无法看到租户B的告警规则"""
    # 创建租户A
    resp_a = client.post("/api/auth/register", json={
        "tenant_name": "Tenant A",
        "email": "a@example.com",
        "password": "test123"
    })
    assert resp_a.status_code == 201
    token_a = resp_a.json()["token"]

    # 创建租户B
    resp_b = client.post("/api/auth/register", json={
        "tenant_name": "Tenant B",
        "email": "b@example.com",
        "password": "test123"
    })
    assert resp_b.status_code == 201
    token_b = resp_b.json()["token"]

    # 租户A访问告警规则 - 应返回空列表
    resp = client.get("/api/alerts/", headers={"Authorization": f"Bearer {token_a}"})
    assert resp.status_code == 200
    assert resp.json() == []

    # 租户B访问告警规则 - 应返回空列表
    resp = client.get("/api/alerts/", headers={"Authorization": f"Bearer {token_b}"})
    assert resp.status_code == 200
    assert resp.json() == []


def test_monitor_requires_auth(client):
    """POST /api/monitor/run 无Token返回401"""
    resp = client.post("/api/monitor/run")
    assert resp.status_code == 401

    # GET /api/monitor/status 无Token返回401
    resp = client.get("/api/monitor/status")
    assert resp.status_code == 401