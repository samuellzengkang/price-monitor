"""商品API路由（多租户）"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from src.api.deps import get_current_user, get_current_tenant
from src.infrastructure.db.session import get_db
from src.infrastructure.db.repositories.product_repo import ProductRepository, QuotaExceededError
from src.core.models import Tenant, User
from src.domain.schemas import ProductCreate, ProductResponse, ProductUpdate, PriceHistoryResponse

router = APIRouter()

@router.get("/", response_model=List[ProductResponse])
async def list_products(
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """获取当前租户的商品列表"""
    repo = ProductRepository(db)
    products = repo.get_by_tenant(tenant.id)
    return [ProductResponse.model_validate(p) for p in products]

@router.post("/", response_model=ProductResponse, status_code=201)
async def create_product(
    data: ProductCreate,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """创建商品（租户隔离+配额检查）"""
    repo = ProductRepository(db)

    # 检查是否已存在
    existing = repo.get_by_platform_sku(
        tenant.id, data.platform, data.product_id, data.sku_id
    )
    if existing:
        raise HTTPException(status_code=400, detail="Product already exists")

    try:
        product = repo.create(tenant.id, data.model_dump())
        return ProductResponse.model_validate(product)
    except QuotaExceededError as e:
        raise HTTPException(
            status_code=402,
            detail={
                "error": "quota_exceeded",
                "message": f"商品配额超限，当前{e.current}个，上限{e.limit}个",
                "current": e.current,
                "limit": e.limit,
                "upgrade_hint": "请升级套餐以增加配额"
            }
        )

@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: int,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """获取单个商品（租户隔离）"""
    repo = ProductRepository(db)
    product = repo.get_by_id(tenant.id, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return ProductResponse.model_validate(product)

@router.delete("/{product_id}")
async def delete_product(
    product_id: int,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """删除商品（租户隔离）"""
    repo = ProductRepository(db)
    success = repo.delete(tenant.id, product_id)
    if not success:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"message": "Deleted"}


@router.patch("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    updates: ProductUpdate,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """更新商品信息（租户隔离）"""
    repo = ProductRepository(db)
    product = repo.update(tenant.id, product_id, updates.model_dump(exclude_unset=True))
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return ProductResponse.model_validate(product)


@router.get("/{product_id}/history", response_model=List[PriceHistoryResponse])
async def get_product_history(
    product_id: int,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """获取商品价格历史（租户隔离）"""
    repo = ProductRepository(db)
    product = repo.get_by_id(tenant.id, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    history = repo.get_history(product_id, tenant.id)
    return [{"crawl_time": h.crawl_time, "price": float(h.price), "crawl_status": h.crawl_status} for h in history]


@router.get("/{product_id}/alerts")
async def get_product_alerts(
    product_id: int,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db)
):
    """获取商品告警规则（租户隔离）"""
    repo = ProductRepository(db)
    product = repo.get_by_id(tenant.id, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    from sqlalchemy import text
    result = db.execute(text("""
        SELECT a.id, a.rule_type, a.threshold, a.is_active
        FROM alert_rules a
        JOIN products p ON a.product_fk = p.id
        WHERE p.id = :product_id AND p.tenant_id = :tenant_id AND a.is_active = true
    """), {"product_id": product_id, "tenant_id": tenant.id})
    alerts = [dict(row._mapping) for row in result]
    return [{"id": a["id"], "rule_type": a["rule_type"], "threshold": float(a["threshold"]), "is_active": a["is_active"]} for a in alerts]