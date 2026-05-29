"""爬虫平台适配器协议和数据结构"""

from dataclasses import dataclass, field, asdict
from decimal import Decimal
from typing import Optional, Protocol, Dict, Any
from pathlib import Path


@dataclass
class PriceResult:
    """统一的价格爬取结果"""

    crawl_status: str  # success/failed/blocked/needs_manual
    price: Optional[Decimal] = None
    original_price: Optional[Decimal] = None
    stock_status: str = "unknown"  # in_stock/out_of_stock/unknown
    error_msg: Optional[str] = None
    raw_snapshot: Optional[str] = None  # 调试用，生产可关
    platform: str = ""
    product_url: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典（兼容现有返回格式）"""
        result = {
            "crawl_status": self.crawl_status,
            "price": float(self.price) if self.price else None,
            "original_price": float(self.original_price) if self.original_price else None,
            "stock_status": self.stock_status,
            "error_msg": self.error_msg,
        }
        if self.raw_snapshot:
            result["raw_snapshot"] = self.raw_snapshot
        return result

    @classmethod
    def success(
        cls,
        price: Decimal,
        original_price: Optional[Decimal] = None,
        stock_status: str = "in_stock",
        platform: str = "",
        product_url: str = "",
    ) -> "PriceResult":
        """创建成功结果"""
        return cls(
            crawl_status="success",
            price=price,
            original_price=original_price,
            stock_status=stock_status,
            platform=platform,
            product_url=product_url,
        )

    @classmethod
    def failed(cls, error_msg: str, platform: str = "", product_url: str = "") -> "PriceResult":
        """创建失败结果"""
        return cls(
            crawl_status="failed",
            error_msg=error_msg,
            platform=platform,
            product_url=product_url,
        )

    @classmethod
    def blocked(cls, error_msg: str, platform: str = "", product_url: str = "") -> "PriceResult":
        """创建被拦截结果"""
        return cls(
            crawl_status="blocked",
            error_msg=error_msg,
            platform=platform,
            product_url=product_url,
        )

    @classmethod
    def needs_manual(cls, error_msg: str, platform: str = "", product_url: str = "") -> "PriceResult":
        """创建需要人工介入结果"""
        return cls(
            crawl_status="needs_manual",
            error_msg=error_msg,
            platform=platform,
            product_url=product_url,
        )


class PlatformAdapter(Protocol):
    """平台爬虫适配器协议（统一接口）"""

    platform: str  # 平台标识: taobao/tmall/jd/1688/doudian

    async def fetch_price(
        self,
        product_url: str,
        sku_id: Optional[str] = None,
    ) -> PriceResult:
        """爬取价格（统一返回PriceResult）"""
        ...

    async def init_browser(self) -> Any:
        """初始化浏览器"""
        ...

    async def close(self) -> None:
        """关闭浏览器"""
        ...


# 平台支持状态枚举
class PlatformStatus:
    """平台支持状态"""

    PRODUCTION_READY = "production_ready"  # 已验证可用于生产
    TESTING = "testing"  # 测试中
    DISABLED = "disabled"  # 显式禁用
    NOT_SUPPORTED = "not_supported"  # 不支持


# 平台配置映射
PLATFORM_CONFIG = {
    "taobao": {"status": PlatformStatus.PRODUCTION_READY, "name": "淘宝"},
    "tmall": {"status": PlatformStatus.PRODUCTION_READY, "name": "天猫"},
    "jd": {"status": PlatformStatus.TESTING, "name": "京东"},
    "1688": {"status": PlatformStatus.DISABLED, "name": "1688"},
    "doudian": {"status": PlatformStatus.DISABLED, "name": "抖店"},
}