"""抖店价格爬虫"""

import re
import logging
from pathlib import Path
from typing import Dict, Optional
from .base_crawler import BaseCrawler

logger = logging.getLogger(__name__)


class DoudianCrawler(BaseCrawler):
    """抖店价格爬虫"""

    PLATFORM = "doudian"

    # 抖店商品页价格选择器
    PRICE_SELECTORS = [
        "[class*='price']",
        ".goods-price",
        ".product-price",
    ]

    async def check_login(self) -> bool:
        """检查登录状态"""
        try:
            await self.page.goto("https://fxg.jinritemai.com", wait_until="networkidle", timeout=30000)
            await self.random_delay(0.5, 1.5)

            login_btn = await self.page.query_selector(".login-btn")
            if login_btn:
                return False
            return True
        except Exception as e:
            logger.warning(f"检查登录状态失败: {e}")
            return False

    async def login_interactive(self) -> bool:
        """交互式登录"""
        try:
            print("请在浏览器中手动登录抖店...")
            await self.page.goto("https://fxg.jinritemai.com/login", wait_until="networkidle")
            await self.page.wait_for_url(lambda url: "jinritemai.com" in url and "login" not in url, timeout=300000)
            print("登录成功！")
            return True
        except Exception as e:
            logger.error(f"登录失败: {e}")
            return False

    async def crawl_price(self, product_url: str, sku_id: Optional[str] = None) -> Dict:
        """爬取商品价格"""
        result = {
            "crawl_status": "failed",
            "price": None,
            "original_price": None,
            "stock_status": "unknown",
            "error_msg": None,
        }

        try:
            await self.page.goto(product_url, wait_until="networkidle", timeout=30000)
            await self.random_delay(1.0, 2.0)

            # 选择SKU
            if sku_id:
                sku_elem = await self.page.query_selector(f"[data-sku-id='{sku_id}']")
                if sku_elem:
                    await sku_elem.click()
                    await self.random_delay(0.5, 1.0)

            # 解析价格
            price_text = None
            for selector in self.PRICE_SELECTORS:
                price_elem = await self.page.query_selector(selector)
                if price_elem:
                    price_text = await price_elem.inner_text()
                    if price_text and re.search(r'\d', price_text):
                        break

            if not price_text:
                result["error_msg"] = "未找到价格元素"
                return result

            price_match = re.search(r'[\d.]+', price_text.replace(",", ""))
            if not price_match:
                result["error_msg"] = f"价格解析失败: {price_text}"
                return result

            result["price"] = float(price_match.group())

            # 检查库存
            stock_elem = await self.page.query_selector("[class*='stock'], .inventory")
            if stock_elem:
                stock_text = await stock_elem.inner_text()
                result["stock_status"] = "in_stock" if "有货" in stock_text else "out_of_stock"

            result["crawl_status"] = "success"
            logger.info(f"抖店价格爬取成功: ¥{result['price']}")

        except Exception as e:
            result["crawl_status"] = "failed"
            result["error_msg"] = str(e)
            logger.error(f"抖店价格爬取失败: {e}")

        return result


def create_doudian_crawler(browser_data_dir: Path, headless: bool = True) -> DoudianCrawler:
    return DoudianCrawler(browser_data_dir, headless)