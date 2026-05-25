"""前端优化API端点测试"""

import pytest
import tempfile
import os
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.models.base import Base
from src.api.app import app
from src.infrastructure.db.session import get_db


@pytest.fixture(scope="function")
def client():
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


def _register_and_login(client: TestClient, email: str) -> str:
    """注册并返回JWT token"""
    resp = client.post("/api/auth/register", json={
        "tenant_name": "Test Tenant",
        "email": email,
        "password": "test123"
    })
    assert resp.status_code == 201
    return resp.json()["token"]


def _create_product(client: TestClient, token: str, product_id: str, platform: str = "taobao") -> int:
    """创建商品并返回商品ID"""
    resp = client.post("/api/products", headers={"Authorization": f"Bearer {token}"}, json={
        "platform": platform,
        "product_id": product_id,
        "product_url": f"https://{product_id}.com"
    })
    assert resp.status_code == 201
    return resp.json()["id"]


def test_update_product(client):
    """PATCH更新商品"""
    token = _register_and_login(client, "update@test.com")
    product_id = _create_product(client, token, "update-test")

    # PATCH更新
    resp = client.patch(
        f"/api/products/{product_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"product_name": "New Name", "target_price": 99.0}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["product_name"] == "New Name"
    assert float(data["target_price"]) == 99.0

    # GET验证更新已持久化
    resp = client.get(
        f"/api/products/{product_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 200
    assert resp.json()["product_name"] == "New Name"


def test_update_product_not_found(client):
    """PATCH不存在的商品返回404"""
    token = _register_and_login(client, "notfound@test.com")
    resp = client.patch(
        "/api/products/99999",
        headers={"Authorization": f"Bearer {token}"},
        json={"product_name": "Fake"}
    )
    assert resp.status_code == 404


def test_update_product_tenant_isolation(client):
    """租户A无法更新租户B的商品"""
    token_a = _register_and_login(client, "tenant-a@test.com")
    token_b = _register_and_login(client, "tenant-b@test.com")

    product_b_id = _create_product(client, token_b, "tenant-b-product")

    # 租户A尝试更新租户B的商品
    resp = client.patch(
        f"/api/products/{product_b_id}",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"product_name": "Hacked"}
    )
    assert resp.status_code == 404


def test_get_product_history(client):
    """GET价格历史"""
    token = _register_and_login(client, "history@test.com")
    product_id = _create_product(client, token, "history-test")

    # 空历史应返回空列表（而非404）
    resp = client.get(
        f"/api/products/{product_id}/history",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_get_product_history_not_found(client):
    """GET不存在商品的历史返回404"""
    token = _register_and_login(client, "hist-nf@test.com")
    resp = client.get(
        "/api/products/99999/history",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 404


def test_get_product_alerts(client):
    """GET告警规则"""
    token = _register_and_login(client, "alerts@test.com")
    product_id = _create_product(client, token, "alerts-test")

    # 无告警规则应返回空列表
    resp = client.get(
        f"/api/products/{product_id}/alerts",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_get_product_alerts_not_found(client):
    """GET不存在商品的告警返回404"""
    token = _register_and_login(client, "alert-nf@test.com")
    resp = client.get(
        "/api/products/99999/alerts",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 404


def test_unauthorized_patch(client):
    """无Token的PATCH返回401"""
    resp = client.patch("/api/products/1", json={"product_name": "Hacked"})
    assert resp.status_code == 401


def test_unauthorized_history(client):
    """无Token的history GET返回401"""
    resp = client.get("/api/products/1/history")
    assert resp.status_code == 401


def test_unauthorized_alerts(client):
    """无Token的alerts GET返回401"""
    resp = client.get("/api/products/1/alerts")
    assert resp.status_code == 401
