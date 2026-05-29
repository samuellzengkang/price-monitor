"""定价建议API"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional
from decimal import Decimal

from src.api.deps import get_current_tenant
from src.infrastructure.db.session import get_db
from src.core.models import Tenant
from src.analytics.pricing_advisor import get_pricingadvisor

router = APIRouter()


@router.post("/suggest")
async def get_pricing_suggestion(
    product_id: int,
    target_margin: Optional[float] = Query(None, description="目标毛利率，如0.2表示20%"),
    category: Optional[str] = Query(None, description="商品类目"),
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """获取AI定价建议"""
    # 验证商品归属
    product_result = db.execute(text("""
        SELECT id, product_name, platform FROM products
        WHERE id = :product_id AND tenant_id = :tenant_id
    """), {"product_id": product_id, "tenant_id": tenant.id})
    product_row = product_result.fetchone()

    if not product_row:
        raise HTTPException(status_code=404, detail="商品不存在或不属于本租户")

    # 获取30天价格历史
    history_result = db.execute(text("""
        SELECT crawl_time, price
        FROM price_history
        WHERE product_fk = :product_id AND crawl_status = 'success'
            AND crawl_time >= NOW() - INTERVAL '30 days'
        ORDER BY crawl_time ASC
    """), {"product_id": product_id})
    history = [{"time": row[0].isoformat(), "price": float(row[1])} for row in history_result]

    if not history:
        return {
            "product_id": product_id,
            "product_name": product_row[1],
            "message": "无足够历史数据生成建议",
            "suggestion": None,
        }

    # 获取定价建议
    advisor = get_pricingadvisor()
    advice = advisor.get_ai_advice(
        product_name=product_row[1],
        platform=product_row[2],
        price_history=history,
        category=category,
        target_margin=target_margin,
    )

    return {
        "product_id": product_id,
        "product_name": product_row[1],
        "platform": product_row[2],
        "current_price": float(advice.current_price),
        "suggestion": {
            "min_price": float(advice.suggested_min),
            "max_price": float(advice.suggested_max),
            "optimal_price": float(advice.suggested_optimal),
            "reasoning": advice.reasoning,
            "confidence": advice.confidence,
            "source": advice.source,
        },
        "target_margin": target_margin,
        "history_days": len(history),
    }


@router.get("/batch")
async def get_batch_suggestions(
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """批量获取所有商品的定价建议（简化版）"""
    # 获取租户所有活跃商品
    products_result = db.execute(text("""
        SELECT p.id, p.product_name, p.platform,
               h.price as current_price
        FROM products p
        LEFT JOIN LATERAL (
            SELECT price
            FROM price_history
            WHERE product_fk = p.id AND crawl_status = 'success'
            ORDER BY crawl_time DESC LIMIT 1
        ) h ON true
        WHERE p.tenant_id = :tenant_id AND p.is_active = true
    """), {"tenant_id": tenant.id})

    suggestions = []
    for row in products_result:
        if row[3]:  # 有当前价格
            current_price = Decimal(str(row[3]))
            # 简化建议：±5%区间
            suggestions.append({
                "product_id": row[0],
                "product_name": row[1],
                "platform": row[2],
                "current_price": float(current_price),
                "suggested_range": {
                    "min": float(current_price * Decimal("0.95")),
                    "max": float(current_price * Decimal("1.05")),
                },
            })

    return {
        "suggestions": suggestions,
        "total": len(suggestions),
        "note": "批量建议为简化版，详细建议请使用/api/advisor/suggest",
    }