"""浏览器池管理"""

import asyncio
import logging
from pathlib import Path
from typing import Dict, Optional
from playwright.async_api import BrowserContext, async_playwright, Playwright

logger = logging.getLogger(__name__)


class BrowserPool:
    """浏览器上下文池（按平台隔离Profile）"""

    def __init__(
        self,
        browser_data_dir: Path,
        headless: bool = True,
        max_contexts_per_platform: int = 2,
    ):
        self.browser_data_dir = browser_data_dir
        self.headless = headless
        self.max_contexts = max_contexts_per_platform

        # 按平台管理的上下文池
        self._contexts: Dict[str, list] = {}  # platform -> [BrowserContext]
        self._locks: Dict[str, asyncio.Lock] = {}  # platform -> Lock
        self._playwright: Optional[Playwright] = None

    async def init(self):
        """初始化Playwright"""
        if not self._playwright:
            self._playwright = await async_playwright().start()
            logger.info("[浏览器池] Playwright初始化完成")

    async def get_context(self, platform: str) -> BrowserContext:
        """获取平台浏览器上下文"""
        if platform not in self._contexts:
            self._contexts[platform] = []
            self._locks[platform] = asyncio.Lock()

        lock = self._locks[platform]

        async with lock:
            # 尝试复用现有上下文
            for ctx in self._contexts[platform]:
                if not ctx._impl_obj._closed:
                    logger.debug(f"[浏览器池] 复用{platform}上下文")
                    return ctx

            # 创建新上下文（如果未达到上限）
            if len(self._contexts[platform]) < self.max_contexts:
                ctx = await self._create_context(platform)
                self._contexts[platform].append(ctx)
                logger.info(f"[浏览器池] 创建{platform}新上下文，当前池大小: {len(self._contexts[platform])}")
                return ctx

            # 等待可用上下文（简单等待）
            logger.warning(f"[浏览器池] {platform}上下文池已满，等待可用...")
            await asyncio.sleep(1.0)

            # 重新检查
            for ctx in self._contexts[platform]:
                if not ctx._impl_obj._closed:
                    return ctx

            # 紧急情况：创建临时上下文（超过上限）
            logger.warning(f"[浏览器池] {platform}紧急创建临时上下文")
            return await self._create_context(platform)

    async def _create_context(self, platform: str) -> BrowserContext:
        """创建平台浏览器上下文"""
        await self.init()

        # 确保Profile目录存在
        platform_dir = self.browser_data_dir / platform
        platform_dir.mkdir(parents=True, exist_ok=True)

        context = await self._playwright.chromium.launch_persistent_context(
            user_data_dir=str(platform_dir),
            headless=self.headless,
            viewport={"width": 1280, "height": 800},
            locale="zh-CN",
            timezone_id="Asia/Shanghai",
        )

        return context

    async def release_context(self, platform: str, context: BrowserContext):
        """释放上下文（不关闭，保留Profile）"""
        # 池化模式下不关闭上下文，保留登录态
        logger.debug(f"[浏览器池] 释放{platform}上下文（保留Profile）")

    async def close_all(self):
        """关闭所有上下文"""
        for platform, contexts in self._contexts.items():
            for ctx in contexts:
                try:
                    if not ctx._impl_obj._closed:
                        await ctx.close()
                except Exception as e:
                    logger.warning(f"[浏览器池] 关闭{platform}上下文失败: {e}")

        if self._playwright:
            await self._playwright.stop()

        self._contexts.clear()
        self._playwright = None
        logger.info("[浏览器池] 所有上下文已关闭")

    async def get_pool_status(self) -> Dict:
        """获取池状态"""
        return {
            platform: {
                "contexts": len(ctxs),
                "max": self.max_contexts,
            }
            for platform, ctxs in self._contexts.items()
        }


# 全局浏览器池实例（单例）
_browser_pool: Optional[BrowserPool] = None


def get_browser_pool(browser_data_dir: Path = None, headless: bool = True) -> BrowserPool:
    """获取浏览器池实例"""
    if _browser_pool is None:
        from src.config import config
        data_dir = browser_data_dir or Path(config.crawler.BROWSER_DATA_DIR)
        _browser_pool = BrowserPool(data_dir, headless)
    return _browser_pool


async def init_browser_pool():
    """初始化浏览器池"""
    pool = get_browser_pool()
    await pool.init()


async def close_browser_pool():
    """关闭浏览器池"""
    global _browser_pool
    if _browser_pool:
        await _browser_pool.close_all()
        _browser_pool = None