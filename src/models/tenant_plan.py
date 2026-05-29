"""租户套餐模型"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from .base import Base
from datetime import datetime
import enum
import json


class PlanType(enum.Enum):
    """套餐类型"""
    TRIAL = "trial"       # 试用版: 10 SKU
    BASIC = "basic"       # 基础版: 50 SKU, ¥99/月
    PRO = "pro"           # 专业版: 200 SKU, ¥299/月
    ENTERPRISE = "enterprise"  # 企业版: 1000 SKU, ¥999/月


class BillingStatus(enum.Enum):
    """计费状态"""
    TRIAL = "trial"       # 试用
    ACTIVE = "active"     # 正常付费
    SUSPENDED = "suspended"  # 暂停
    CANCELLED = "cancelled"  # 取消


class TenantPlan(Base):
    """租户套餐配额"""

    __tablename__ = "tenant_plans"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, unique=True)
    plan_type = Column(Enum(PlanType), nullable=False, default=PlanType.TRIAL)
    max_products = Column(Integer, nullable=False, default=10)
    max_crawls_per_day = Column(Integer, nullable=False, default=100)
    enabled_platforms_json = Column(Text, default='["taobao", "tmall"]')  # JSON格式
    webhook_url = Column(Text)
    billing_customer_id = Column(Text)  # Stripe/Ping++客户ID
    billing_status = Column(String(20), default="trial")
    trial_ends_at = Column(DateTime)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关联
    tenant = relationship("Tenant")

    @property
    def enabled_platforms(self) -> list:
        """获取启用平台列表"""
        if self.enabled_platforms_json:
            return json.loads(self.enabled_platforms_json)
        return ["taobao", "tmall"]

    def set_enabled_platforms(self, platforms: list):
        """设置启用平台列表"""
        self.enabled_platforms_json = json.dumps(platforms)

    def to_dict(self):
        """转换为字典"""
        return {
            "id": self.id,
            "tenant_id": self.tenant_id,
            "plan_type": self.plan_type.value,
            "max_products": self.max_products,
            "max_crawls_per_day": self.max_crawls_per_day,
            "enabled_platforms": self.enabled_platforms,
            "webhook_url": self.webhook_url,
            "billing_status": self.billing_status,
            "trial_ends_at": self.trial_ends_at.isoformat() if self.trial_ends_at else None,
        }


# 套餐定价配置
PLAN_CONFIG = {
    PlanType.TRIAL: {
        "name": "试用版",
        "max_products": 10,
        "max_crawls_per_day": 100,
        "price_monthly": 0,
        "platforms": ["taobao", "tmall"],
    },
    PlanType.BASIC: {
        "name": "基础版",
        "max_products": 50,
        "max_crawls_per_day": 500,
        "price_monthly": 99,
        "platforms": ["taobao", "tmall", "jd"],
    },
    PlanType.PRO: {
        "name": "专业版",
        "max_products": 200,
        "max_crawls_per_day": 2000,
        "price_monthly": 299,
        "platforms": ["taobao", "tmall", "jd", "1688", "doudian"],
    },
    PlanType.ENTERPRISE: {
        "name": "企业版",
        "max_products": 1000,
        "max_crawls_per_day": 10000,
        "price_monthly": 999,
        "platforms": ["taobao", "tmall", "jd", "1688", "doudian"],
    },
}