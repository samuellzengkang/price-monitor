"""计费模块（预留接口）

当前为stub实现，后续可对接：
- Stripe（国际支付）
- Ping++（国内支付）
- 微信支付/支付宝
"""

from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime

# 计费模块目录（占位）
BILLING_DIR = Path(__file__).parent


class BillingProvider:
    """计费提供商基类"""

    def create_customer(self, tenant_id: int, email: str) -> str:
        """创建支付客户"""
        raise NotImplementedError

    def create_subscription(self, customer_id: str, plan_id: str) -> Dict:
        """创建订阅"""
        raise NotImplementedError

    def cancel_subscription(self, subscription_id: str) -> Dict:
        """取消订阅"""
        raise NotImplementedError

    def get_invoice(self, subscription_id: str) -> Dict:
        """获取发票"""
        raise NotImplementedError


class StubBillingProvider(BillingProvider):
    """Stub计费提供商（手动开通）"""

    def create_customer(self, tenant_id: int, email: str) -> str:
        """Stub: 返回模拟客户ID"""
        return f"stub_customer_{tenant_id}"

    def create_subscription(self, customer_id: str, plan_id: str) -> Dict:
        """Stub: 返回模拟订阅"""
        return {
            "subscription_id": f"stub_sub_{datetime.now().strftime('%Y%m%d')}",
            "customer_id": customer_id,
            "plan_id": plan_id,
            "status": "manual_pending",
            "message": "请手动开通套餐（联系客服）",
        }

    def cancel_subscription(self, subscription_id: str) -> Dict:
        """Stub: 返回取消确认"""
        return {
            "subscription_id": subscription_id,
            "status": "cancelled",
            "cancelled_at": datetime.now().isoformat(),
        }

    def get_invoice(self, subscription_id: str) -> Dict:
        """Stub: 返回模拟发票"""
        return {
            "invoice_id": f"stub_inv_{datetime.now().strftime('%Y%m%d')}",
            "subscription_id": subscription_id,
            "status": "manual_payment",
            "message": "手动付款请联系客服",
        }


# 当前使用Stub提供商
billing_provider = StubBillingProvider()


def get_billing_provider() -> BillingProvider:
    """获取计费提供商"""
    return billing_provider


# 计费预留文档
BILLING_README = """
# 计费模块预留设计

## 当前状态
- Stub实现：手动开通套餐
- API端点：GET /api/billing/plan

## 后续对接方案

### Stripe对接
```python
import stripe
stripe.api_key = "sk_xxx"

# 创建客户
customer = stripe.Customer.create(email=user_email)

# 创建订阅
subscription = stripe.Subscription.create(
    customer=customer.id,
    items=[{"price": "price_xxx"}]
)
```

### Ping++对接
```python
import pingpp
pingpp.api_key = "sk_xxx"

# 创建支付
charge = pingpp.Charge.create(
    order_no="xxx",
    amount=100,  # 单位：分
    channel="alipay_pc_direct",
    subject="套餐订阅"
)
```

## 套餐定价

| 套餐 | SKU数 | 月费 |
|------|--------|------|
| 基础版 | 50 | ¥99 |
| 专业版 | 200 | ¥299 |
| 企业版 | 1000 | ¥999 |

## 手动开通流程

1. 用户选择套餐
2. 系统生成客户ID（billing_customer_id）
3. 用户联系客服付款
4. 客服手动更新tenant_plans.plan_type

## 文件结构（后续实现）
- billing/__init__.py
- billing/stripe_provider.py
- billing/pingpp_provider.py
- billing/invoice_generator.py
"""