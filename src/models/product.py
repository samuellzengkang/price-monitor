"""商品模型"""

from sqlalchemy import Column, Integer, String, Boolean, Numeric, Text, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from .base import Base, TimestampMixin


class Product(Base, TimestampMixin):
    """监控商品"""

    __tablename__ = "products"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    platform = Column(String(20), nullable=False)  # taobao/jd/1688/doudian
    product_id = Column(String(100), nullable=False)  # 平台商品ID
    product_url = Column(String(500), nullable=False)
    product_name = Column(String(200))
    sku_id = Column(String(100))
    sku_name = Column(String(200))
    target_price = Column(Numeric(18, 2))  # 告警阈值价格
    is_active = Column(Boolean, default=True)

    # 关联
    tenant = relationship("Tenant", back_populates="products")
    price_history = relationship("PriceHistory", back_populates="product", lazy="dynamic")
    alert_rules = relationship("AlertRule", back_populates="product", lazy="dynamic")

    __table_args__ = (UniqueConstraint("tenant_id", "platform", "product_id", "sku_id", name="uq_product_tenant_platform_sku"),)

    def __repr__(self):
        return f"<Product {self.platform}:{self.product_id} - {self.product_name}>"