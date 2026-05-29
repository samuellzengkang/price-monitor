"""平台配置API"""

from fastapi import APIRouter
from typing import List, Dict

from src.config import config
from src.crawlers.platform_adapter import PLATFORM_CONFIG, PlatformStatus

router = APIRouter()


@router.get("/")
async def list_platforms():
    """获取所有平台配置"""
    platforms = []
    for platform, cfg in PLATFORM_CONFIG.items():
        platforms.append({
            "id": platform,
            "name": cfg["name"],
            "status": cfg["status"],
            "enabled": platform in config.crawler.enabled_platforms_list,
        })
    return platforms


@router.get("/enabled")
async def get_enabled_platforms():
    """获取启用平台列表（供前端下拉框使用）"""
    return {
        "platforms": config.crawler.enabled_platforms_list,
        "total": len(config.crawler.enabled_platforms_list),
    }


@router.get("/{platform}/status")
async def get_platform_status(platform: str):
    """获取单个平台状态"""
    if platform not in PLATFORM_CONFIG:
        return {"error": "平台不存在", "platform": platform}

    cfg = PLATFORM_CONFIG[platform]
    return {
        "platform": platform,
        "name": cfg["name"],
        "status": cfg["status"],
        "enabled": platform in config.crawler.enabled_platforms_list,
        "message": _get_status_message(cfg["status"]),
    }


def _get_status_message(status: str) -> str:
    """状态说明消息"""
    messages = {
        PlatformStatus.PRODUCTION_READY: "已验证可用于生产环境",
        PlatformStatus.TESTING: "测试中，部分商品可能爬取失败",
        PlatformStatus.DISABLED: "已禁用，暂不支持",
        PlatformStatus.NOT_SUPPORTED: "不支持该平台",
    }
    return messages.get(status, "未知状态")