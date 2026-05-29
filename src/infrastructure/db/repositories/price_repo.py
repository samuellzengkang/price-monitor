"""价格历史数据仓库（多租户）"""

from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional, List, Dict, Any
from datetime import datetime
from decimal import Decimal

from src.models.price_history import PriceHistory
from src.models.product import Product


class PriceRepository:
    """价格历史数据操作（租户隔离）"""

    def __init__(self, session: Session):
        self.session = session

    def get_latest_by_tenant(self, tenant_id: int) -> List[Dict[str, Any]]:
        """获取租户所有商品的最新价格"""
        result = self.session.execute(text("""
            SELECT DISTINCT ON (h.product_fk)
                h.product_fk, h.price, h.crawl_time, h.crawl_status,
                p.id, p.product_name, p.platform, p.target_price, p.is_active
            FROM price_history h
            JOIN products p ON h.product_fk = p.id
            WHERE h.crawl_status = 'success'
                AND p.is_active = true
                AND p.tenant_id = :tenant_id
            ORDER BY h.product_fk, h.crawl_time DESC
        """), {"tenant_id": tenant_id})
        return [dict(row._mapping) for row in result]

    def get_by_product(self, tenant_id: int, product_id: int, limit: int = 50) -> List[Dict[str, Any]]:
        """获取商品价格历史（租户隔离）"""
        result = self.session.execute(text("""
            SELECT h.id, h.crawl_time, h.price, h.original_price,
                   h.stock_status, h.crawl_status, h.error_msg
            FROM price_history h
            JOIN products p ON h.product_fk = p.id
            WHERE p.id = :product_id
                AND p.tenant_id = :tenant_id
                AND h.crawl_status = 'success'
            ORDER BY h.crawl_time DESC
            LIMIT :limit
        """), {"tenant_id": tenant_id, "product_id": product_id, "limit": limit})
        return [dict(row._mapping) for row in result]

    def get_chart_data(self, tenant_id: int, product_id: int, days: int = 30) -> Dict[str, Any]:
        """获取商品价格图表数据（租户隔离）"""
        result = self.session.execute(text("""
            SELECT h.crawl_time, h.price
            FROM price_history h
            JOIN products p ON h.product_fk = p.id
            WHERE p.id = :product_id
                AND p.tenant_id = :tenant_id
                AND h.crawl_status = 'success'
                AND h.crawl_time >= NOW() - INTERVAL '%s days'
            ORDER BY h.crawl_time ASC
        """) % days, {"tenant_id": tenant_id, "product_id": product_id})
        data = [dict(row._mapping) for row in result]

        return {
            "product_id": product_id,
            "data": data,
            "min_price": min(d["price"] for d in data) if data else None,
            "max_price": max(d["price"] for d in data) if data else None,
            "avg_price": float(sum(d["price"] for d in data) / len(data)) if data else None,
        }

    def list_by_tenant(
        self,
        tenant_id: int,
        product_id: Optional[int] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """获取价格历史列表（租户隔离）"""
        sql = """
            SELECT h.id, h.product_fk, h.crawl_time, h.price, h.original_price,
                   h.stock_status, h.crawl_status, h.error_msg,
                   p.product_name, p.platform
            FROM price_history h
            JOIN products p ON h.product_fk = p.id
            WHERE p.tenant_id = :tenant_id
        """
        params = {"tenant_id": tenant_id, "limit": limit}

        if product_id:
            sql += " AND h.product_fk = :product_id"
            params["product_id"] = product_id

        sql += " ORDER BY h.crawl_time DESC LIMIT :limit"

        result = self.session.execute(text(sql), params)
        return [dict(row._mapping) for row in result]

    def create(
        self,
        tenant_id: int,
        product_fk: int,
        price: Decimal,
        crawl_status: str = "success",
        error_msg: str = None,
        original_price: Decimal = None,
        stock_status: str = None
    ) -> PriceHistory:
        """创建价格记录"""
        history = PriceHistory(
            tenant_id=tenant_id,
            product_fk=product_fk,
            crawl_time=datetime.now(),
            price=price,
            original_price=original_price,
            stock_status=stock_status,
            crawl_status=crawl_status,
            error_msg=error_msg
        )
        self.session.add(history)
        self.session.commit()
        return history