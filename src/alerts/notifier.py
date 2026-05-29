"""多平台推送通知模块

支持平台:
- 企业微信 (WeCom)
- 飞书 (Lark/Feishu)
- 钉钉 (DingTalk)
"""

import os
import logging
import requests
from datetime import datetime
from typing import Dict, Optional, List
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class BaseNotifier(ABC):
    """推送通知基类"""

    def __init__(self, webhook_url: str = None):
        self.webhook_url = webhook_url
        self.platform_name = "Unknown"

    @abstractmethod
    def send_price_alert(self, alert: Dict) -> Dict:
        """发送价格告警"""
        pass

    @abstractmethod
    def test_connection(self) -> bool:
        """测试连接"""
        pass

    def _build_alert_content(self, alert: Dict) -> str:
        """构建告警内容文本"""
        change_direction = "下降" if alert['change_pct'] < 0 else "上涨"
        return f"""
商品: {alert.get('product_name', '未知')}
平台: {alert['platform']}
变化: 价格{change_direction}
当前价格: ¥{alert['new_price']:.2f}
历史价格: ¥{alert['old_price']:.2f}
变化幅度: {abs(alert['change_pct']) * 100:.1f}%
触发时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
商品链接: {alert['product_url']}
"""


class WeComNotifier(BaseNotifier):
    """企业微信推送"""

    def __init__(self, webhook_url: str = None):
        super().__init__(webhook_url or os.getenv("WECOM_WEBHOOK_URL"))
        self.platform_name = "企业微信"

    def send_price_alert(self, alert: Dict) -> Dict:
        """发送价格告警（Markdown格式）"""
        if not self.webhook_url:
            logger.warning(f"[{self.platform_name}] Webhook未配置")
            return {"is_pushed": False, "error": "Webhook未配置", "platform": self.platform_name}

        content = f"""## 价格监控告警

**商品**: {alert.get('product_name', '未知')}
**平台**: {alert['platform']}
**变化**: {alert['message']}
**当前价格**: ¥{alert['new_price']:.2f}
**历史价格**: ¥{alert['old_price']:.2f}
**变化幅度**: {abs(alert['change_pct']) * 100:.1f}%

---
触发时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
商品链接: [点击查看]({alert['product_url']})
"""

        message = {"msgtype": "markdown", "markdown": {"content": content}}

        try:
            response = requests.post(self.webhook_url, json=message, timeout=10)
            result = response.json()

            if result.get("errcode") == 0:
                logger.info(f"[{self.platform_name}] 推送成功: {alert['product_name']}")
                return {
                    "is_pushed": True,
                    "push_time": datetime.now().isoformat(),
                    "platform": self.platform_name,
                }
            else:
                logger.error(f"[{self.platform_name}] 推送失败: {result.get('errmsg')}")
                return {"is_pushed": False, "error": result.get("errmsg"), "platform": self.platform_name}

        except requests.RequestException as e:
            logger.error(f"[{self.platform_name}] 推送异常: {e}")
            return {"is_pushed": False, "error": str(e), "platform": self.platform_name}

    def test_connection(self) -> bool:
        """测试连接"""
        if not self.webhook_url:
            return False

        test_message = {"msgtype": "text", "text": {"content": "价格监控系统测试推送"}}
        try:
            response = requests.post(self.webhook_url, json=test_message, timeout=10)
            result = response.json()
            return result.get("errcode") == 0
        except Exception as e:
            logger.error(f"[{self.platform_name}] 测试失败: {e}")
            return False


class FeishuNotifier(BaseNotifier):
    """飞书推送"""

    def __init__(self, webhook_url: str = None):
        super().__init__(webhook_url or os.getenv("FEISHU_WEBHOOK_URL"))
        self.platform_name = "飞书"

    def send_price_alert(self, alert: Dict) -> Dict:
        """发送价格告警（飞书卡片消息）"""
        if not self.webhook_url:
            logger.warning(f"[{self.platform_name}] Webhook未配置")
            return {"is_pushed": False, "error": "Webhook未配置", "platform": self.platform_name}

        # 飞书卡片消息格式
        message = {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": "价格监控告警"},
                    "template": "red" if alert['change_pct'] < 0 else "green"
                },
                "elements": [
                    {"tag": "div", "fields": [
                        {"is_short": True, "text": {"tag": "lark_md", "content": f"**商品**\n{alert.get('product_name', '未知')}"}},
                        {"is_short": True, "text": {"tag": "lark_md", "content": f"**平台**\n{alert['platform']}"}},
                    ]},
                    {"tag": "div", "fields": [
                        {"is_short": True, "text": {"tag": "lark_md", "content": f"**当前价格**\n¥{alert['new_price']:.2f}"}},
                        {"is_short": True, "text": {"tag": "lark_md", "content": f"**变化幅度**\n{abs(alert['change_pct']) * 100:.1f}%"}},
                    ]},
                    {"tag": "note", "elements": [
                        {"tag": "plain_text", "content": f"触发时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"}
                    ]}
                ]
            }
        }

        try:
            response = requests.post(self.webhook_url, json=message, timeout=10)
            result = response.json()

            if result.get("StatusCode") == 0 or result.get("code") == 0:
                logger.info(f"[{self.platform_name}] 推送成功: {alert['product_name']}")
                return {
                    "is_pushed": True,
                    "push_time": datetime.now().isoformat(),
                    "platform": self.platform_name,
                }
            else:
                logger.error(f"[{self.platform_name}] 推送失败: {result.get('msg')}")
                return {"is_pushed": False, "error": result.get("msg"), "platform": self.platform_name}

        except requests.RequestException as e:
            logger.error(f"[{self.platform_name}] 推送异常: {e}")
            return {"is_pushed": False, "error": str(e), "platform": self.platform_name}

    def test_connection(self) -> bool:
        """测试连接"""
        if not self.webhook_url:
            return False

        test_message = {"msg_type": "text", "content": {"text": "价格监控系统测试推送"}}
        try:
            response = requests.post(self.webhook_url, json=test_message, timeout=10)
            result = response.json()
            return result.get("StatusCode") == 0 or result.get("code") == 0
        except Exception as e:
            logger.error(f"[{self.platform_name}] 测试失败: {e}")
            return False


class DingTalkNotifier(BaseNotifier):
    """钉钉推送"""

    def __init__(self, webhook_url: str = None, secret: str = None):
        super().__init__(webhook_url or os.getenv("DINGTALK_WEBHOOK_URL"))
        self.secret = secret or os.getenv("DINGTALK_SECRET")
        self.platform_name = "钉钉"

    def _sign_url(self) -> str:
        """钉钉签名（可选）"""
        if not self.secret:
            return self.webhook_url

        import hmac
        import hashlib
        import base64
        import time
        import urllib.parse

        timestamp = str(round(time.time() * 1000))
        string_to_sign = f"{timestamp}\n{self.secret}"
        hmac_code = hmac.new(
            self.secret.encode("utf-8"),
            string_to_sign.encode("utf-8"),
            digestmod=hashlib.sha256
        ).digest()
        sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))

        return f"{self.webhook_url}&timestamp={timestamp}&sign={sign}"

    def send_price_alert(self, alert: Dict) -> Dict:
        """发送价格告警（Markdown格式）"""
        if not self.webhook_url:
            logger.warning(f"[{self.platform_name}] Webhook未配置")
            return {"is_pushed": False, "error": "Webhook未配置", "platform": self.platform_name}

        content = f"""### 价格监控告警

**商品**: {alert.get('product_name', '未知')}
**平台**: {alert['platform']}
**变化**: {alert['message']}
**当前价格**: ¥{alert['new_price']:.2f}
**变化幅度**: {abs(alert['change_pct']) * 100:.1f}%

触发时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

        message = {"msgtype": "markdown", "markdown": {"title": "价格监控告警", "text": content}}

        try:
            url = self._sign_url() if self.secret else self.webhook_url
            response = requests.post(url, json=message, timeout=10)
            result = response.json()

            if result.get("errcode") == 0:
                logger.info(f"[{self.platform_name}] 推送成功: {alert['product_name']}")
                return {
                    "is_pushed": True,
                    "push_time": datetime.now().isoformat(),
                    "platform": self.platform_name,
                }
            else:
                logger.error(f"[{self.platform_name}] 推送失败: {result.get('errmsg')}")
                return {"is_pushed": False, "error": result.get("errmsg"), "platform": self.platform_name}

        except requests.RequestException as e:
            logger.error(f"[{self.platform_name}] 推送异常: {e}")
            return {"is_pushed": False, "error": str(e), "platform": self.platform_name}

    def test_connection(self) -> bool:
        """测试连接"""
        if not self.webhook_url:
            return False

        test_message = {"msgtype": "text", "text": {"content": "价格监控系统测试推送"}}
        try:
            url = self._sign_url() if self.secret else self.webhook_url
            response = requests.post(url, json=test_message, timeout=10)
            result = response.json()
            return result.get("errcode") == 0
        except Exception as e:
            logger.error(f"[{self.platform_name}] 测试失败: {e}")
            return False


class MultiPlatformNotifier:
    """多平台推送通知器（支持租户级Webhook）"""

    def __init__(self, tenant_webhook_url: str = None):
        self.tenant_webhook_url = tenant_webhook_url
        self.notifiers: List[BaseNotifier] = []
        self._init_notifiers()

    def _init_notifiers(self):
        """初始化推送平台"""
        # 优先使用租户级Webhook（企业微信格式）
        if self.tenant_webhook_url:
            self.notifiers.append(WeComNotifier(self.tenant_webhook_url))
            logger.info(f"[通知] 使用租户级Webhook")
            return

        # 回退：全局环境变量配置
        if os.getenv("WECOM_WEBHOOK_URL"):
            self.notifiers.append(WeComNotifier())

        if os.getenv("FEISHU_WEBHOOK_URL"):
            self.notifiers.append(FeishuNotifier())

        if os.getenv("DINGTALK_WEBHOOK_URL"):
            self.notifiers.append(DingTalkNotifier())

        if not self.notifiers:
            logger.warning("未配置任何推送平台")

    def send_alert(self, alert: Dict) -> List[Dict]:
        """发送告警到所有配置的平台"""
        results = []
        for notifier in self.notifiers:
            result = notifier.send_price_alert(alert)
            results.append(result)
        return results

    def test_all(self) -> Dict[str, bool]:
        """测试所有平台连接"""
        results = {}
        for notifier in self.notifiers:
            results[notifier.platform_name] = notifier.test_connection()
        return results

    def get_configured_platforms(self) -> List[str]:
        """获取已配置的平台列表"""
        return [n.platform_name for n in self.notifiers]


def get_tenant_webhook_url(db_url: str, tenant_id: int) -> Optional[str]:
    """从数据库获取租户Webhook URL"""
    from sqlalchemy import create_engine, text
    engine = create_engine(db_url)
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT webhook_url FROM tenant_plans WHERE tenant_id = :tenant_id
        """), {"tenant_id": tenant_id})
        row = result.fetchone()
        return row[0] if row and row[0] else None


# 便捷函数
def send_price_alert(alert: Dict, tenant_id: int = None, db_url: str = None) -> List[Dict]:
    """发送价格告警（支持租户级Webhook）"""
    webhook_url = None
    if tenant_id and db_url:
        webhook_url = get_tenant_webhook_url(db_url, tenant_id)

    notifier = MultiPlatformNotifier(webhook_url)
    return notifier.send_alert(alert)