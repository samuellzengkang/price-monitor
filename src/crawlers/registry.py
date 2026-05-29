"""爬虫平台注册表"""

from typing import Dict, Type, Optional, List
from pathlib import Path

from src.crawlers.platform_adapter import PLATFORM_CONFIG, PlatformStatus
from src.crawlers.base_crawler import BaseCrawler


# 爬虫类注册表（延迟导入避免循环依赖）
CRAWLER_CLASSES: Dict[str, str] = {
    "taobao": "src.crawlers.taobao:TaobaoCrawler",
    "tmall": "src.crawlers.taobao:TaobaoCrawler",  # 天猫复用淘宝爬虫
    "jd": "src.crawlers.jd:JDCrawler",
    "1688": "src.crawlers.alibaba:AlibabaCrawler",
    "doudian": "src.crawlers.doudian:DoudianCrawler",
}


def get_crawler_class(platform: str) -> Optional[Type[BaseCrawler]]:
    """获取平台爬虫类"""
    if platform not in CRAWLER_CLASSES:
        return None

    # 动态导入
    module_path, class_name = CRAWLER_CLASSES[platform].split(":")
    import importlib
    module = importlib.import_module(module_path)
    return getattr(module, class_name, None)


def create_crawler(
    platform: str,
    browser_data_dir: Path,
    headless: bool = True,
) -> Optional[BaseCrawler]:
    """创建平台爬虫实例"""
    crawler_class = get_crawler_class(platform)
    if not crawler_class:
        return None
    return crawler_class(browser_data_dir, headless)


def get_enabled_platforms() -> List[str]:
    """获取启用平台列表"""
    return [
        platform for platform, config in PLATFORM_CONFIG.items()
        if config["status"] == PlatformStatus.PRODUCTION_READY
    ]


def is_platform_enabled(platform: str) -> bool:
    """检查平台是否启用"""
    if platform not in PLATFORM_CONFIG:
        return False
    return PLATFORM_CONFIG[platform]["status"] == PlatformStatus.PRODUCTION_READY


def get_platform_status(platform: str) -> str:
    """获取平台状态"""
    if platform not in PLATFORM_CONFIG:
        return PlatformStatus.NOT_SUPPORTED
    return PLATFORM_CONFIG[platform]["status"]