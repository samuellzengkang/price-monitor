"""租户设置API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from pydantic import BaseModel
from typing import Optional, List

from src.api.deps import get_current_tenant
from src.infrastructure.db.session import get_db
from src.core.models import Tenant
from src.models.tenant_plan import PLAN_CONFIG, PlanType

router = APIRouter()


class WebhookUpdate(BaseModel):
    """Webhook更新请求"""
    webhook_url: Optional[str] = None


class PlanInfo(BaseModel):
    """套餐信息"""
    plan_type: str
    name: str
    max_products: int
    max_crawls_per_day: int
    price_monthly: int
    platforms: List[str]


@router.get("/")
async def get_settings(
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """获取租户设置"""
    # 获取套餐信息
    result = db.execute(text("""
        SELECT plan_type, max_products, max_crawls_per_day, enabled_platforms_json, webhook_url
        FROM tenant_plans WHERE tenant_id = :tenant_id
    """), {"tenant_id": tenant.id})
    row = result.fetchone()

    if not row:
        return {
            "plan": {"plan_type": "trial", "max_products": 10},
            "webhook_url": None,
        }

    import json
    enabled_platforms = json.loads(row[3]) if row[3] else ["taobao", "tmall"]

    return {
        "plan": {
            "plan_type": row[0],
            "max_products": row[1],
            "max_crawls_per_day": row[2],
            "enabled_platforms": enabled_platforms,
        },
        "webhook_url": row[4],
        "tenant_id": tenant.id,
    }


@router.patch("/notifications")
async def update_webhook(
    data: WebhookUpdate,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """更新租户Webhook配置"""
    result = db.execute(text("""
        UPDATE tenant_plans SET webhook_url = :webhook_url, updated_at = NOW()
        WHERE tenant_id = :tenant_id
    """), {"tenant_id": tenant.id, "webhook_url": data.webhook_url})
    db.commit()

    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="租户套餐配置不存在")

    return {"status": "updated", "webhook_url": data.webhook_url}


@router.get("/quota")
async def get_quota(
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """获取租户配额状态"""
    # 当前商品数量
    result = db.execute(text("""
        SELECT COUNT(*) FROM products WHERE tenant_id = :tenant_id AND is_active = true
    """), {"tenant_id": tenant.id})
    current_count = result.scalar()

    # 配额上限
    result = db.execute(text("""
        SELECT max_products FROM tenant_plans WHERE tenant_id = :tenant_id
    """), {"tenant_id": tenant.id})
    limit = result.scalar() or 10

    return {
        "current": current_count,
        "limit": limit,
        "available": limit - current_count,
        "usage_pct": round(current_count / limit * 100, 1) if limit > 0 else 0,
    }


@router.get("/plans")
async def list_available_plans():
    """获取所有可用套餐列表"""
    plans = []
    for plan_type, config in PLAN_CONFIG.items():
        plans.append(PlanInfo(
            plan_type=plan_type.value,
            name=config["name"],
            max_products=config["max_products"],
            max_crawls_per_day=config["max_crawls_per_day"],
            price_monthly=config["price_monthly"],
            platforms=config["platforms"],
        ))
    return plans