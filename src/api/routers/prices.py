"""价格历史API（多租户）"""

from fastapi import APIRouter, HTTPException, Query, Depends
from sqlalchemy.orm import Session
from typing import List, Optional

from src.api.deps import get_current_tenant
from src.infrastructure.db.session import get_db
from src.infrastructure.db.repositories.price_repo import PriceRepository
from src.core.models import Tenant

router = APIRouter()


@router.get("/", response_model=List[dict])
async def list_price_history(
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    product_id: Optional[int] = Query(None, description="商品ID筛选"),
    limit: int = Query(100, ge=1, le=500),
):
    """获取价格历史列表（租户隔离）"""
    repo = PriceRepository(db)
    return repo.list_by_tenant(tenant.id, product_id, limit)


@router.get("/latest", response_model=List[dict])
async def get_latest_prices(
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """获取租户所有商品的最新价格"""
    repo = PriceRepository(db)
    return repo.get_latest_by_tenant(tenant.id)


@router.get("/product/{product_id}", response_model=List[dict])
async def get_product_price_history(
    product_id: int,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    limit: int = Query(50),
):
    """获取单个商品的价格历史（租户隔离）"""
    repo = PriceRepository(db)
    history = repo.get_by_product(tenant.id, product_id, limit)

    if not history:
        raise HTTPException(status_code=404, detail="商品无价格历史或不属于本租户")

    return history


@router.get("/product/{product_id}/chart")
async def get_price_chart_data(
    product_id: int,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    days: int = Query(30, ge=1, le=90),
):
    """获取商品价格图表数据（租户隔离）"""
    repo = PriceRepository(db)
    return repo.get_chart_data(tenant.id, product_id, days)