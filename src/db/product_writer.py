"""商品数据库操作（同步版本）"""

import re
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session

from src.models import Product, PriceHistory


class ProductWriter:
    """商品数据库写入器"""

    def __init__(self, database_url: str):
        self.engine = create_engine(database_url)
        self.Session = sessionmaker(bind=self.engine)

    def upsert_product(self, data: Dict[str, Any]) -> Product:
        """插入或更新商品"""
        with self.Session() as session:
            # 查找已有商品
            existing = session.query(Product).filter(
                Product.platform == data["platform"],
                Product.product_id == data["product_id"],
                Product.sku_id == data.get("sku_id"),
            ).first()

            now = datetime.now()

            if existing:
                # 更新
                existing.product_name = data.get("product_name", existing.product_name)
                existing.product_url = data["product_url"]
                existing.target_price = data.get("target_price", existing.target_price)
                existing.is_active = data.get("is_active", existing.is_active)
                existing.updated_at = now
                session.commit()
                return existing
            else:
                # 新增
                product = Product(
                    platform=data["platform"],
                    product_id=data["product_id"],
                    product_url=data["product_url"],
                    product_name=data.get("product_name"),
                    sku_id=data.get("sku_id"),
                    sku_name=data.get("sku_name"),
                    target_price=data.get("target_price"),
                    is_active=data.get("is_active", True),
                    created_at=now,
                    updated_at=now,
                )
                session.add(product)
                session.commit()
                session.refresh(product)
                return product

    def add_price_history(
        self,
        product_fk: int,
        price: float,
        original_price: Optional[float] = None,
        stock_status: str = "unknown",
        crawl_status: str = "success",
        error_msg: Optional[str] = None,
    ) -> PriceHistory:
        """添加价格历史记录"""
        with self.Session() as session:
            history = PriceHistory(
                product_fk=product_fk,
                crawl_time=datetime.now(),
                price=price,
                original_price=original_price,
                stock_status=stock_status,
                crawl_status=crawl_status,
                error_msg=error_msg,
            )
            session.add(history)
            session.commit()
            session.refresh(history)
            return history

    def get_products(self, is_active: bool = True) -> list[Product]:
        """获取所有监控商品"""
        with self.Session() as session:
            return session.query(Product).filter(Product.is_active == is_active).all()

    def get_latest_price(self, product_fk: int) -> Optional[float]:
        """获取商品最新价格"""
        with self.Session() as session:
            latest = session.query(PriceHistory).filter(
                PriceHistory.product_fk == product_fk,
                PriceHistory.crawl_status == "success",
            ).order_by(PriceHistory.crawl_time.desc()).first()
            return latest.price if latest else None