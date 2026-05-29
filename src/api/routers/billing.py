"""计费API（预留stub）"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text

from src.api.deps import get_current_tenant
from src.infrastructure.db.session import get_db
from src.core.models import Tenant
from src.billing import get_billing_provider, BILLING_README
from src.models.tenant_plan import PLAN_CONFIG, PlanType

router = APIRouter()


@router.get("/plan")
async def get_billing_plan(
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """获取租户当前套餐和计费信息"""
    result = db.execute(text("""
        SELECT plan_type, billing_customer_id, billing_status, trial_ends_at
        FROM tenant_plans WHERE tenant_id = :tenant_id
    """), {"tenant_id": tenant.id})
    row = result.fetchone()

    if not row:
        return {"plan_type": "trial", "billing_status": "trial"}

    plan_type = row[0]
    plan_config = PLAN_CONFIG.get(PlanType(plan_type), PLAN_CONFIG[PlanType.TRIAL])

    return {
        "plan_type": plan_type,
        "plan_name": plan_config["name"],
        "price_monthly": plan_config["price_monthly"],
        "billing_customer_id": row[1],
        "billing_status": row[2],
        "trial_ends_at": row[3].isoformat() if row[3] else None,
        "manual_upgrade": True,  # 当前仅支持手动升级
        "upgrade_hint": "请联系客服开通更高套餐",
    }


@router.get("/plans")
async def list_plans_for_purchase():
    """获取可购买的套餐列表"""
    plans = []
    for plan_type, config in PLAN_CONFIG.items():
        if plan_type != PlanType.TRIAL:  # 试用版不可购买
            plans.append({
                "plan_type": plan_type.value,
                "name": config["name"],
                "max_products": config["max_products"],
                "price_monthly": config["price_monthly"],
                "platforms": config["platforms"],
            })
    return plans


@router.post("/upgrade")
async def request_upgrade(
    plan_type: str,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """请求套餐升级（stub：创建客户ID等待手动开通）"""
    try:
        target_plan = PlanType(plan_type)
    except ValueError:
        raise HTTPException(status_code=400, detail="无效的套餐类型")

    if target_plan == PlanType.TRIAL:
        raise HTTPException(status_code=400, detail="试用版无需升级")

    # Stub: 创建客户ID
    billing = get_billing_provider()
    customer_id = billing.create_customer(tenant.id, tenant.email if hasattr(tenant, 'email') else f"tenant_{tenant.id}")

    # 更新billing_customer_id
    result = db.execute(text("""
        UPDATE tenant_plans
        SET billing_customer_id = :customer_id, updated_at = NOW()
        WHERE tenant_id = :tenant_id
    """), {"tenant_id": tenant.id, "customer_id": customer_id})
    db.commit()

    target_config = PLAN_CONFIG[target_plan]

    return {
        "status": "upgrade_requested",
        "plan_type": plan_type,
        "plan_name": target_config["name"],
        "price_monthly": target_config["price_monthly"],
        "customer_id": customer_id,
        "message": f"升级请求已提交，请联系客服支付¥{target_config['price_monthly']}开通{target_config['name']}",
    }


@router.get("/docs")
async def get_billing_docs():
    """获取计费模块设计文档"""
    return {"readme": BILLING_README}