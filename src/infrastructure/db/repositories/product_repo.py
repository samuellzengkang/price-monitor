"""商品数据仓库（多租户）"""

from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional, List, Dict, Any
from src.models.product import Product
from datetime import datetime


class QuotaExceededError(Exception):
    """配额超限异常"""
    def __init__(self, tenant_id: int, current: int, limit: int):
        self.tenant_id = tenant_id
        self.current = current
        self.limit = limit
        super().__init__(f"租户{tenant_id}商品配额超限: 当前{current}, 上限{limit}")


class ProductRepository:
    """商品数据操作（租户隔离）"""

    def __init__(self, session: Session):
        self.session = session

    def get_quota_limit(self, tenant_id: int) -> int:
        """获取租户配额上限"""
        result = self.session.execute(text("""
            SELECT max_products FROM tenant_plans WHERE tenant_id = :tenant_id
        """), {"tenant_id": tenant_id})
        row = result.fetchone()
        return row[0] if row else 10  # 默认试用版10个

    def check_quota(self, tenant_id: int) -> bool:
        """检查租户配额是否充足"""
        current_count = self.count_by_tenant(tenant_id)
        limit = self.get_quota_limit(tenant_id)
        return current_count < limit

    def get_by_tenant(self, tenant_id: int, active_only: bool = True) -> List[Product]:
        """获取租户的所有商品"""
        query = self.session.query(Product).filter(Product.tenant_id == tenant_id)
        if active_only:
            query = query.filter(Product.is_active == True)
        return query.all()

    def get_by_id(self, tenant_id: int, product_id: int) -> Optional[Product]:
        """获取单个商品（租户隔离）"""
        return self.session.query(Product).filter(
            Product.id == product_id,
            Product.tenant_id == tenant_id
        ).first()

    def create(self, tenant_id: int, data: Dict[str, Any]) -> Product:
        """创建商品（配额检查）"""
        # 检查配额
        current_count = self.count_by_tenant(tenant_id)
        limit = self.get_quota_limit(tenant_id)
        if current_count >= limit:
            raise QuotaExceededError(tenant_id, current_count, limit)

        product = Product(tenant_id=tenant_id, **data)
        self.session.add(product)
        self.session.commit()
        return product

    def update(self, tenant_id: int, product_id: int, data: Dict[str, Any]) -> Optional[Product]:
        """更新商品"""
        product = self.get_by_id(tenant_id, product_id)
        if not product:
            return None
        for key, value in data.items():
            setattr(product, key, value)
        self.session.commit()
        return product

    def delete(self, tenant_id: int, product_id: int) -> bool:
        """删除商品（软删除）"""
        product = self.get_by_id(tenant_id, product_id)
        if not product:
            return False
        product.is_active = False
        self.session.commit()
        return True

    def get_history(self, product_id: int, tenant_id: int, limit: int = 30) -> List["PriceHistory"]:
        """获取商品价格历史（租户隔离）"""
        from src.models.price_history import PriceHistory
        return self.session.query(PriceHistory).join(Product).filter(
            PriceHistory.product_fk == product_id,
            Product.tenant_id == tenant_id
        ).order_by(PriceHistory.crawl_time.desc()).limit(limit).all()

    def count_by_tenant(self, tenant_id: int) -> int:
        """统计租户商品数量"""
        return self.session.query(Product).filter(
            Product.tenant_id == tenant_id,
            Product.is_active == True
        ).count()

    def get_by_platform_sku(self, tenant_id: int, platform: str, product_id: str, sku_id: str = None) -> Optional[Product]:
        """按平台+商品ID+SKU查找（租户内唯一）"""
        return self.session.query(Product).filter(
            Product.tenant_id == tenant_id,
            Product.platform == platform,
            Product.product_id == product_id,
            Product.sku_id == sku_id
        ).first()