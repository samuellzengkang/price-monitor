"""告警规则模型"""

from sqlalchemy import Column, Integer, String, Numeric, Boolean, DateTime, ForeignKey, Text, Index
from sqlalchemy.orm import relationship
from .base import Base, TimestampMixin


class AlertRule(Base, TimestampMixin):
    """告警规则"""

    __tablename__ = "alert_rules"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)  # 租户隔离
    product_fk = Column(Integer, ForeignKey("products.id"), nullable=False)
    rule_type = Column(String(20), nullable=False)  # price_drop/price_raise/stock_change
    threshold = Column(Numeric(8, 4), nullable=False)  # 0.10 = 10%
    compare_mode = Column(String(20), default="percentage")  # percentage/absolute
    min_price = Column(Numeric(18, 2))  # 绝对价格阈值
    is_active = Column(Boolean, default=True)
    cooldown_hours = Column(Integer, default=24)  # 冷却时间（防重复告警）
    last_triggered = Column(DateTime)  # 最后触发时间

    # 关联
    product = relationship("Product", back_populates="alert_rules")

    __table_args__ = (
        Index("idx_alert_rules_tenant_id", "tenant_id"),
    )

    def __repr__(self):
        return f"<AlertRule {self.rule_type}: {self.threshold} for product {self.product_fk}>"


class AlertLog(Base):
    """告警日志"""

    __tablename__ = "alert_logs"

    id = Column(Integer, primary_key=True)
    rule_fk = Column(Integer, ForeignKey("alert_rules.id"), nullable=False)
    product_fk = Column(Integer, ForeignKey("products.id"), nullable=False)
    trigger_time = Column(DateTime, nullable=False)
    old_price = Column(Numeric(18, 2))
    new_price = Column(Numeric(18, 2))
    change_pct = Column(Numeric(8, 4))
    message = Column(Text)
    push_status = Column(String(20), default="pending")  # pending/success/failed
    push_time = Column(DateTime)
    push_error = Column(Text)