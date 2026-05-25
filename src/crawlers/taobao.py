"""淘宝/天猫价格爬虫"""

import re
import asyncio
import logging
from pathlib import Path
from typing import Dict, Optional
from .base_crawler import BaseCrawler

logger = logging.getLogger(__name__)


class TaobaoCrawler(BaseCrawler):
    """淘宝/天猫价格爬虫"""

    PLATFORM = "taobao"

    # 价格元素选择器（多个尝试）
    PRICE_SELECTORS = [
        ".tb-detail-price",  # 淘宝详情页
        ".Price--priceText",  # 天猫新版
        ".tm-price",  # 天猫旧版
        ".promotions-price",  # 天猫促销价
        "span[class*='Price--price']",  # 天猫价格span
        "div[class*='price'] span",  # 通配div+span
        "[class*='price']",  # 通配匹配
    ]

    async def check_login(self) -> bool:
        """检查登录状态"""
        try:
            await self.page.goto("https://www.taobao.com", wait_until="networkidle", timeout=30000)
            await self.random_delay(0.5, 1.5)

            # 检查登录按钮是否存在
            login_btn = await self.page.query_selector(".site-nav-sign a")
            if login_btn:
                text = await login_btn.inner_text()
                return "登录" not in text
            return True  # 无登录按钮，认为已登录
        except Exception as e:
            logger.warning(f"检查登录状态失败: {e}")
            return False

    async def login_interactive(self) -> bool:
        """交互式登录"""
        try:
            print("请在浏览器中手动登录淘宝...")
            await self.page.goto("https://login.taobao.com", wait_until="networkidle")

            # 等待登录完成（最多5分钟）
            await self.page.wait_for_url(lambda url: "taobao.com" in url and "login" not in url, timeout=300000)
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
            # 访问商品页（使用更宽松的等待条件）
            await self.page.goto(product_url, wait_until="domcontentloaded", timeout=60000)
            # 等待页面稳定
            await asyncio.sleep(3.0)  # 增加等待时间，确保页面渲染完成

            # 选择SKU（如有）
            if sku_id:
                sku_elem = await self.page.query_selector(f"[data-sku-id='{sku_id}']")
                if sku_elem:
                    await sku_elem.click()
                    await self.random_delay(0.5, 1.0)
                else:
                    sku_elem = await self.page.query_selector(f"[data-value='{sku_id}']")
                    if sku_elem:
                        await sku_elem.click()
                        await self.random_delay(0.5, 1.0)

            # 使用JavaScript提取包含￥符号的价格文本
            # 天猫新版页面使用动态CSS class，无法用固定选择器匹配
            price_text = await self.page.evaluate("""
                () => {
                    // 搜索所有包含￥或¥符号的元素
                    const elements = document.querySelectorAll('*');
                    for (const el of elements) {
                        const text = el.innerText || el.textContent;
                        if (text && (text.includes('￥') || text.includes('¥'))) {
                            // 提取短文本（价格通常很短）
                            const cleanText = text.trim();
                            if (cleanText.length < 50) {
                                return cleanText;
                            }
                        }
                    }
                    return null;
                }
            """)

            if not price_text:
                # 回退：尝试传统CSS选择器
                for selector in self.PRICE_SELECTORS:
                    price_elem = await self.page.query_selector(selector)
                    if price_elem:
                        price_text = await price_elem.inner_text()
                        if price_text and re.search(r'\d', price_text):
                            break

            if not price_text:
                result["crawl_status"] = "failed"
                result["error_msg"] = "未找到价格元素"
                return result

            # 解析价格（提取数字部分）
            price_match = re.search(r'[￥¥]?\s*([\d.]+)', price_text.replace(",", ""))
            if not price_match:
                result["crawl_status"] = "failed"
                result["error_msg"] = f"价格解析失败: {price_text}"
                return result

            result["price"] = float(price_match.group(1))

            # 尝试获取原价
            original_elem = await self.page.query_selector(".tb-detail-original-price, .Price--originPrice")
            if original_elem:
                original_text = await original_elem.inner_text()
                original_match = re.search(r'[\d.]+', original_text.replace(",", ""))
                if original_match:
                    result["original_price"] = float(original_match.group())

            # 检查库存状态
            stock_elem = await self.page.query_selector(".tb-detail-stock, .StockStatus--text")
            if stock_elem:
                stock_text = await stock_elem.inner_text()
                result["stock_status"] = "in_stock" if "有货" in stock_text or "现货" in stock_text else "out_of_stock"

            result["crawl_status"] = "success"
            logger.info(f"淘宝价格爬取成功: ¥{result['price']}")

        except Exception as e:
            result["crawl_status"] = "failed"
            result["error_msg"] = str(e)
            logger.error(f"淘宝价格爬取失败: {e}")

        return result


# 便捷工厂函数
def create_taobao_crawler(browser_data_dir: Path, headless: bool = True) -> TaobaoCrawler:
    return TaobaoCrawler(browser_data_dir, headless)