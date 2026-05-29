"""价格分析API"""

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Optional
from datetime import datetime
import json

from src.api.deps import get_current_tenant
from src.infrastructure.db.session import get_db
from src.core.models import Tenant

router = APIRouter()


@router.get("/price-trends")
async def get_price_trends(
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    product_ids: Optional[str] = Query(None, description="商品ID列表，逗号分隔"),
    days: int = Query(30, ge=1, le=90, description="分析天数"),
):
    """获取价格趋势分析"""
    # 解析商品ID
    if product_ids:
        pid_list = [int(p.strip()) for p in product_ids.split(",") if p.strip()]
    else:
        # 获取租户所有活跃商品
        result = db.execute(text("""
            SELECT id FROM products
            WHERE tenant_id = :tenant_id AND is_active = true
            LIMIT 5
        """), {"tenant_id": tenant.id})
        pid_list = [row[0] for row in result]

    if not pid_list:
        return {"products": [], "message": "无活跃商品"}

    trends = []
    for pid in pid_list:
        # 获取商品信息
        product_result = db.execute(text("""
            SELECT id, product_name, platform FROM products
            WHERE id = :pid AND tenant_id = :tenant_id
        """), {"pid": pid, "tenant_id": tenant.id})
        product_row = product_result.fetchone()
        if not product_row:
            continue

        # 获取价格历史
        history_result = db.execute(text("""
            SELECT crawl_time, price
            FROM price_history
            WHERE product_fk = :pid AND crawl_status = 'success'
                AND crawl_time >= NOW() - INTERVAL '%s days'
            ORDER BY crawl_time ASC
        """) % days, {"pid": pid})
        history = [
            {"time": row[0].isoformat(), "price": float(row[1])}
            for row in history_result
        ]

        if history:
            prices = [h["price"] for h in history]
            trends.append({
                "product_id": pid,
                "product_name": product_row[1],
                "platform": product_row[2],
                "data": history,
                "stats": {
                    "min": min(prices),
                    "max": max(prices),
                    "avg": round(sum(prices) / len(prices), 2),
                    "current": prices[-1],
                    "count": len(prices),
                },
            })

    return {
        "products": trends,
        "days": days,
        "tenant_id": tenant.id,
    }


@router.get("/anomalies")
async def get_anomalies(
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    days: int = Query(7, ge=1, le=30, description="检测窗口天数"),
):
    """获取价格异动检测结果"""
    from src.analytics.price_anomaly import PriceAnomalyDetector
    from src.config import config

    detector = PriceAnomalyDetector(config.db.DATABASE_URL)
    anomalies = detector.detect_for_tenant(tenant.id)

    return {
        "anomalies": [
            {
                "type": a.anomaly_type,
                "product_id": a.product_id,
                "product_name": a.product_name,
                "platform": a.platform,
                "current_price": float(a.current_price),
                "reference_price": float(a.reference_price),
                "change_pct": round(a.change_pct * 100, 1),
                "std_dev": a.std_dev,
                "message": a.message,
                "detected_at": a.detected_at.isoformat(),
            }
            for a in anomalies
        ],
        "total": len(anomalies),
        "critical_count": len([a for a in anomalies if a.anomaly_type == "critical"]),
        "warning_count": len([a for a in anomalies if a.anomaly_type == "warning"]),
    }


@router.get("/comparison")
async def get_product_comparison(
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """获取商品价格对比（多SKU叠加）"""
    result = db.execute(text("""
        SELECT p.id, p.product_name, p.platform, p.target_price,
               h.price as current_price, h.crawl_time
        FROM products p
        LEFT JOIN LATERAL (
            SELECT price, crawl_time
            FROM price_history
            WHERE product_fk = p.id AND crawl_status = 'success'
            ORDER BY crawl_time DESC LIMIT 1
        ) h ON true
        WHERE p.tenant_id = :tenant_id AND p.is_active = true
        ORDER BY p.id
    """), {"tenant_id": tenant.id})

    products = []
    for row in result:
        products.append({
            "product_id": row[0],
            "product_name": row[1],
            "platform": row[2],
            "target_price": float(row[3]) if row[3] else None,
            "current_price": float(row[4]) if row[4] else None,
            "last_crawl": row[5].isoformat() if row[5] else None,
            "gap_to_target": round(float(row[4] - row[3]) if row[4] and row[3] else 0, 2),
        })

    return {
        "products": products,
        "total": len(products),
        "summary": {
            "with_target": len([p for p in products if p["target_price"]]),
            "below_target": len([p for p in products if p["target_price"] and p["current_price"] and p["current_price"] < p["target_price"]]),
        },
    }


@router.get("/export")
async def export_price_data(
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    days: int = Query(30, ge=1, le=90),
    format: str = Query("json", description="导出格式: json/csv"),
):
    """导出价格数据"""
    result = db.execute(text("""
        SELECT p.id, p.product_name, p.platform, p.product_url,
               h.crawl_time, h.price, h.crawl_status
        FROM products p
        JOIN price_history h ON p.id = h.product_fk
        WHERE p.tenant_id = :tenant_id
            AND h.crawl_time >= NOW() - INTERVAL '%s days'
        ORDER BY p.id, h.crawl_time ASC
    """) % days, {"tenant_id": tenant.id})

    data = []
    for row in result:
        data.append({
            "product_id": row[0],
            "product_name": row[1],
            "platform": row[2],
            "product_url": row[3],
            "crawl_time": row[4].isoformat(),
            "price": float(row[5]),
            "status": row[6],
        })

    if format == "csv":
        # 生成CSV格式字符串
        csv_lines = ["product_id,product_name,platform,crawl_time,price,status"]
        for d in data:
            csv_lines.append(f"{d['product_id']},{d['product_name']},{d['platform']},{d['crawl_time']},{d['price']},{d['status']}")
        return {
            "format": "csv",
            "data": "\n".join(csv_lines),
            "rows": len(data),
        }

    return {
        "format": "json",
        "data": data,
        "rows": len(data),
    }