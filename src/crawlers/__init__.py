"""爬虫模块"""

from .base_crawler import BaseCrawler
from .platform_adapter import PriceResult, PlatformAdapter, PlatformStatus, PLATFORM_CONFIG
from .registry import get_crawler_class, create_crawler, get_enabled_platforms, is_platform_enabled

__all__ = [
    "BaseCrawler",
    "PriceResult",
    "PlatformAdapter",
    "PlatformStatus",
    "PLATFORM_CONFIG",
    "get_crawler_class",
    "create_crawler",
    "get_enabled_platforms",
    "is_platform_enabled",
]