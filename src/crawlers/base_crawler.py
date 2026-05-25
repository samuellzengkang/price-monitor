"""电商价格爬虫基类（Playwright持久化登录态）"""

import asyncio
import random
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Optional
from playwright.async_api import BrowserContext, Page, async_playwright, Playwright


class BaseCrawler(ABC):
    """电商价格爬虫基类"""

    PLATFORM: str  # 子类必须定义: taobao/jd/1688/doudian

    def __init__(self, browser_data_dir: Path, headless: bool = True):
        self.browser_data_dir = browser_data_dir
        self.headless = headless
        self._playwright: Optional[Playwright] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None

    async def init_browser(self) -> BrowserContext:
        """初始化浏览器持久化上下文"""
        # 确保目录存在
        platform_dir = self.browser_data_dir / self.PLATFORM
        platform_dir.mkdir(parents=True, exist_ok=True)

        self._playwright = await async_playwright().start()
        self.context = await self._playwright.chromium.launch_persistent_context(
            user_data_dir=str(platform_dir),
            headless=self.headless,
            viewport={"width": 1280, "height": 800},
            locale="zh-CN",
            timezone_id="Asia/Shanghai",
        )
        self.page = await self.context.new_page()
        return self.context

    @abstractmethod
    async def check_login(self) -> bool:
        """检查登录状态"""
        pass

    @abstractmethod
    async def login_interactive(self) -> bool:
        """交互式登录（等待用户手动登录）"""
        pass

    @abstractmethod
    async def crawl_price(self, product_url: str, sku_id: Optional[str] = None) -> Dict:
        """爬取商品价格

        Returns:
            {
                "crawl_status": "success" | "failed" | "blocked",
                "price": float,
                "original_price": float,
                "stock_status": "in_stock" | "out_of_stock" | "unknown",
                "error_msg": str
            }
        """
        pass

    async def random_delay(self, min_seconds: float = 1.0, max_seconds: float = 3.0):
        """随机延迟（反爬）"""
        delay = random.uniform(min_seconds, max_seconds)
        await asyncio.sleep(delay)

    async def ensure_login(self) -> bool:
        """确保登录状态"""
        if await self.check_login():
            return True

        print(f"[{self.PLATFORM}] 登录态失效，请手动登录...")
        if self.headless:
            # 非headless模式让用户登录
            await self.context.close()
            self._playwright.chromium.launch_persistent_context(
                user_data_dir=str(self.browser_data_dir / self.PLATFORM),
                headless=False,
                viewport={"width": 1280, "height": 800},
                locale="zh-CN",
            )

        return await self.login_interactive()

    async def close(self):
        """关闭浏览器"""
        if self.context:
            await self.context.close()
        if self._playwright:
            await self._playwright.stop()
        self._playwright = None
        self.context = None
        self.page = None

    async def __aenter__(self):
        await self.init_browser()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()