"""价格历史模型"""

from sqlalchemy import Column, Integer, Numeric, String, Text, DateTime, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from .base import Base


class PriceHistory(Base):
    """价格历史"""

    __tablename__ = "price_history"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)  # 租户隔离
    product_fk = Column(Integer, ForeignKey("products.id"), nullable=False)
    crawl_time = Column(DateTime, nullable=False)
    price = Column(Numeric(18, 2), nullable=False)
    original_price = Column(Numeric(18, 2))  # 原价（如有折扣）
    stock_status = Column(String(20))  # in_stock/out_of_stock/unknown
    crawl_status = Column(String(20), default="success")  # success/failed/blocked
    error_msg = Column(Text)

    # 关联
    product = relationship("Product", back_populates="price_history")

    __table_args__ = (
        UniqueConstraint("product_fk", "crawl_time", name="uq_price_history_product_time"),
        Index("idx_price_history_tenant_id", "tenant_id"),
    )

    def __repr__(self):
        return f"<PriceHistory {self.product_fk}: ¥{self.price} @ {self.crawl_time}>"