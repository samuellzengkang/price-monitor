"""统计信息API（多租户）"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime

from src.api.deps import get_current_tenant
from src.infrastructure.db.session import get_db
from src.core.models import Tenant

router = APIRouter()


@router.get("/")
async def get_stats(
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """获取租户统计信息"""
    # 活跃商品数
    active_products = db.execute(text("""
        SELECT COUNT(*) FROM products
        WHERE tenant_id = :tenant_id AND is_active = true
    """), {"tenant_id": tenant.id}).scalar()

    # 今日爬取次数
    today_crawls = db.execute(text("""
        SELECT COUNT(*) FROM price_history h
        JOIN products p ON h.product_fk = p.id
        WHERE p.tenant_id = :tenant_id AND h.crawl_time >= CURRENT_DATE
    """), {"tenant_id": tenant.id}).scalar()

    # 今日告警次数
    today_alerts = db.execute(text("""
        SELECT COUNT(*) FROM alert_logs l
        JOIN products p ON l.product_fk = p.id
        WHERE p.tenant_id = :tenant_id AND l.trigger_time >= CURRENT_DATE
    """), {"tenant_id": tenant.id}).scalar()

    # 最近爬取时间
    last_crawl = db.execute(text("""
        SELECT MAX(h.crawl_time) FROM price_history h
        JOIN products p ON h.product_fk = p.id
        WHERE p.tenant_id = :tenant_id
    """), {"tenant_id": tenant.id}).scalar()

    return {
        "active_products": active_products,
        "today_crawls": today_crawls,
        "today_alerts": today_alerts,
        "last_crawl_time": last_crawl.isoformat() if last_crawl else None,
        "tenant_id": tenant.id,
    }