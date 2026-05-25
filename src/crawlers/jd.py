"""京东价格爬虫"""

import re
import asyncio
import logging
from pathlib import Path
from typing import Dict, Optional
from .base_crawler import BaseCrawler

logger = logging.getLogger(__name__)


class JDCrawler(BaseCrawler):
    """京东价格爬虫"""

    PLATFORM = "jd"

    PRICE_SELECTORS = [
        ".J-p-price",  # 京东价格主类
        ".summary-price-wrap .price",
        "[class*='price']",
    ]

    async def check_login(self) -> bool:
        """检查登录状态"""
        try:
            await self.page.goto("https://www.jd.com", wait_until="domcontentloaded", timeout=30000)
            await self.random_delay(0.5, 1.5)

            # 检查登录状态（查看用户名元素）
            login_btn = await self.page.query_selector(".login-btn")
            if login_btn:
                return False
            # 检查是否有用户名显示
            user_name = await self.page.query_selector(".nickname")
            return user_name is not None
        except Exception as e:
            logger.warning(f"检查登录状态失败: {e}")
            return False

    async def login_interactive(self) -> bool:
        """交互式登录"""
        try:
            print("请在浏览器中手动登录京东...")
            await self.page.goto("https://passport.jd.com/new/login.aspx", wait_until="domcontentloaded")
            await self.page.wait_for_url(lambda url: "jd.com" in url and "login" not in url, timeout=300000)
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
            await self.page.goto(product_url, wait_until="domcontentloaded", timeout=60000)
            await asyncio.sleep(3.0)  # 等待页面渲染完成

            # 选择SKU
            if sku_id:
                sku_elem = await self.page.query_selector(f"[data-sku='{sku_id}']")
                if sku_elem:
                    await sku_elem.click()
                    await self.random_delay(0.5, 1.0)

            # 使用JavaScript精确提取价格（京东页面也有动态元素）
            price_text = await self.page.evaluate("""
                () => {
                    // 查找包含￥符号的元素，优先查找短文本
                    const elements = document.querySelectorAll('*');
                    let candidates = [];
                    for (const el of elements) {
                        const text = el.innerText || el.textContent;
                        if (text && (text.includes('￥') || text.includes('¥') || text.includes('￥'))) {
                            const cleanText = text.trim();
                            // 价格文本通常很短（少于30字符）
                            if (cleanText.length < 30 && /\\d/.test(cleanText)) {
                                candidates.push(cleanText);
                            }
                        }
                    }
                    // 返回最短的有效候选（通常是纯价格）
                    if (candidates.length > 0) {
                        // 按长度排序，取最短
                        candidates.sort((a, b) => a.length - b.length);
                        return candidates[0];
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
                result["error_msg"] = "未找到价格元素"
                return result

            # 解析价格（提取数字）
            price_match = re.search(r'[￥¥￥]?\s*([\d.]+)', price_text.replace(",", ""))
            if not price_match:
                result["error_msg"] = f"价格解析失败: {price_text}"
                return result

            result["price"] = float(price_match.group(1))

            # 尝试获取原价
            original_elem = await self.page.query_selector(".original-price, .J-original-price")
            if original_elem:
                original_text = await original_elem.inner_text()
                original_match = re.search(r'[\d.]+', original_text.replace(",", ""))
                if original_match:
                    result["original_price"] = float(original_match.group())

            # 检查库存
            stock_elem = await self.page.query_selector(".stock, .service-info")
            if stock_elem:
                stock_text = await stock_elem.inner_text()
                result["stock_status"] = "in_stock" if "有货" in stock_text or "现货" in stock_text else "out_of_stock"

            result["crawl_status"] = "success"
            logger.info(f"京东价格爬取成功: ¥{result['price']}")

        except Exception as e:
            result["crawl_status"] = "failed"
            result["error_msg"] = str(e)
            logger.error(f"京东价格爬取失败: {e}")

        return result


def create_jd_crawler(browser_data_dir: Path, headless: bool = True) -> JDCrawler:
    return JDCrawler(browser_data_dir, headless)