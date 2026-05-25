"""价格历史API"""

from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from datetime import datetime
from sqlalchemy import create_engine, text

from src.config import config

router = APIRouter()
engine = create_engine(config.db.DATABASE_URL)


@router.get("/", response_model=List[dict])
async def list_price_history(
    product_id: Optional[int] = Query(None, description="商品ID筛选"),
    limit: int = Query(100, ge=1, le=500),
):
    """获取价格历史列表"""
    with engine.connect() as conn:
        sql = """
            SELECT h.id, h.product_fk, h.crawl_time, h.price, h.original_price,
                   h.stock_status, h.crawl_status, h.error_msg,
                   p.product_name, p.platform
            FROM price_history h
            JOIN products p ON h.product_fk = p.id
        """
        params = {}

        if product_id:
            sql += " WHERE h.product_fk = :product_id"
            params["product_id"] = product_id

        sql += " ORDER BY h.crawl_time DESC LIMIT :limit"
        params["limit"] = limit

        result = conn.execute(text(sql), params)
        return [dict(row._mapping) for row in result]


@router.get("/latest", response_model=List[dict])
async def get_latest_prices():
    """获取所有商品最新价格"""
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT DISTINCT ON (h.product_fk)
                h.product_fk, h.price, h.crawl_time, h.crawl_status,
                p.id, p.product_name, p.platform, p.target_price, p.is_active
            FROM price_history h
            JOIN products p ON h.product_fk = p.id
            WHERE h.crawl_status = 'success' AND p.is_active = true
            ORDER BY h.product_fk, h.crawl_time DESC
        """))
        return [dict(row._mapping) for row in result]


@router.get("/product/{product_id}", response_model=List[dict])
async def get_product_price_history(product_id: int, limit: int = Query(50)):
    """获取单个商品的价格历史"""
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT id, crawl_time, price, original_price, stock_status, crawl_status
            FROM price_history
            WHERE product_fk = :product_id AND crawl_status = 'success'
            ORDER BY crawl_time DESC LIMIT :limit
        """), {"product_id": product_id, "limit": limit})

        history = [dict(row._mapping) for row in result]

        if not history:
            raise HTTPException(status_code=404, detail="商品无价格历史")

        return history


@router.get("/product/{product_id}/chart")
async def get_price_chart_data(product_id: int, days: int = Query(30, ge=1, le=90)):
    """获取商品价格图表数据（前端使用）"""
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT crawl_time, price
            FROM price_history
            WHERE product_fk = :product_id AND crawl_status = 'success'
            AND crawl_time >= NOW() - INTERVAL '%s days'
            ORDER BY crawl_time ASC
        """) % days, {"product_id": product_id})

        data = [dict(row._mapping) for row in result]

        return {
            "product_id": product_id,
            "data": data,
            "min_price": min(d["price"] for d in data) if data else None,
            "max_price": max(d["price"] for d in data) if data else None,
            "avg_price": sum(d["price"] for d in data) / len(data) if data else None,
        }