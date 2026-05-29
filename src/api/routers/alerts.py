"""告警规则API（多租户）"""

from fastapi import APIRouter, HTTPException, Query, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from decimal import Decimal

from src.api.deps import get_current_tenant
from src.infrastructure.db.session import get_db
from src.infrastructure.db.repositories.alert_repo import AlertRepository
from src.infrastructure.db.repositories.product_repo import ProductRepository
from src.core.models import Tenant

router = APIRouter()


class AlertRuleCreate(BaseModel):
    """告警规则创建请求"""
    product_fk: int
    rule_type: str  # price_drop / price_raise
    threshold: float
    compare_mode: str = "percentage"  # percentage / absolute
    min_price: Optional[float] = None
    cooldown_hours: int = 24


class AlertRuleUpdate(BaseModel):
    """告警规则更新请求"""
    threshold: Optional[float] = None
    is_active: Optional[bool] = None
    cooldown_hours: Optional[int] = None


@router.get("/", response_model=List[dict])
async def list_alert_rules(
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    product_id: Optional[int] = Query(None, description="商品ID筛选"),
    is_active: bool = Query(True, description="是否只返回活跃规则"),
):
    """获取告警规则列表（租户隔离）"""
    repo = AlertRepository(db)
    return repo.list_by_tenant(tenant.id, product_id, is_active)


@router.get("/{rule_id}", response_model=dict)
async def get_alert_rule(
    rule_id: int,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """获取单个告警规则（租户隔离）"""
    repo = AlertRepository(db)
    rule = repo.get_by_id(tenant.id, rule_id)

    if not rule:
        raise HTTPException(status_code=404, detail="规则不存在或不属于本租户")

    return rule


@router.post("/", response_model=dict)
async def create_alert_rule(
    rule: AlertRuleCreate,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """创建告警规则（租户隔离）"""
    # 验证商品属于本租户
    product_repo = ProductRepository(db)
    product = product_repo.get_by_id(tenant.id, rule.product_fk)
    if not product:
        raise HTTPException(status_code=404, detail="商品不存在或不属于本租户")

    alert_repo = AlertRepository(db)
    created = alert_repo.create(
        tenant_id=tenant.id,
        product_fk=rule.product_fk,
        rule_type=rule.rule_type,
        threshold=Decimal(str(rule.threshold)),
        compare_mode=rule.compare_mode,
        min_price=Decimal(str(rule.min_price)) if rule.min_price else None,
        cooldown_hours=rule.cooldown_hours
    )

    return {"id": created.id, "status": "created"}


@router.patch("/{rule_id}", response_model=dict)
async def update_alert_rule(
    rule_id: int,
    rule: AlertRuleUpdate,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """更新告警规则（租户隔离）"""
    alert_repo = AlertRepository(db)
    updated = alert_repo.update(
        tenant_id=tenant.id,
        rule_id=rule_id,
        threshold=Decimal(str(rule.threshold)) if rule.threshold else None,
        is_active=rule.is_active,
        cooldown_hours=rule.cooldown_hours
    )

    if not updated:
        raise HTTPException(status_code=404, detail="规则不存在或不属于本租户")

    return {"status": "updated", "id": rule_id}


@router.delete("/{rule_id}")
async def delete_alert_rule(
    rule_id: int,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """删除告警规则（租户隔离）"""
    alert_repo = AlertRepository(db)
    success = alert_repo.delete(tenant.id, rule_id)

    if not success:
        raise HTTPException(status_code=404, detail="规则不存在或不属于本租户")

    return {"status": "deleted", "id": rule_id}


@router.get("/logs", response_model=List[dict])
async def list_alert_logs(
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
):
    """获取告警日志（租户隔离）"""
    alert_repo = AlertRepository(db)
    return alert_repo.list_logs_by_tenant(tenant.id, limit)