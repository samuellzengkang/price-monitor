"""商品API路由（多租户）"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from src.api.deps import get_current_user, get_current_tenant
from src.infrastructure.db.session import get_db
from src.infrastructure.db.repositories.product_repo import ProductRepository
from src.core.models import Tenant, User
from src.domain.schemas import ProductCreate, ProductResponse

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
    """创建商品（租户隔离）"""
    repo = ProductRepository(db)

    # 检查是否已存在
    existing = repo.get_by_platform_sku(
        tenant.id, data.platform, data.product_id, data.sku_id
    )
    if existing:
        raise HTTPException(status_code=400, detail="Product already exists")

    product = repo.create(tenant.id, data.model_dump())
    return ProductResponse.model_validate(product)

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