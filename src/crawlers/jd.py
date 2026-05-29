"""京东价格爬虫（分层反爬策略 L1-L4）"""

import re
import asyncio
import logging
import json
from decimal import Decimal
from pathlib import Path
from typing import Dict, Optional, List
from .base_crawler import BaseCrawler
from .platform_adapter import PriceResult, PlatformStatus

logger = logging.getLogger(__name__)


class JDCrawler(BaseCrawler):
    """京东价格爬虫（分层反爬策略）

    策略层级:
    - L1: Playwright登录态Profile（browser_data/jd/）
    - L2: 页面JS提取 + 等待网络idle
    - L3: XHR响应捕获（监听非h5st接口）
    - L4: 标记needs_manual + 返回详细错误
    """

    PLATFORM = "jd"
    STATUS = PlatformStatus.TESTING  # 测试中，非生产就绪

    # 价格选择器（L2备用）
    PRICE_SELECTORS = [
        ".J-p-price",
        ".summary-price-wrap .price",
        "[class*='price']",
        ".price-warp .price",
    ]

    # XHR接口监听（L3层）
    PRICE_API_PATTERNS = [
        "p.m.jd.com",
        "api.m.jd.com",
        "item.m.jd.com",
    ]

    async def check_login(self) -> bool:
        """L1: 检查登录状态"""
        try:
            await self.page.goto("https://www.jd.com", wait_until="domcontentloaded", timeout=30000)
            await self.random_delay(0.5, 1.5)

            # 检查登录按钮
            login_btn = await self.page.query_selector(".login-btn")
            if login_btn:
                logger.warning("[JD L1] 未登录，需要登录态")
                return False

            # 检查用户名显示
            user_name = await self.page.query_selector(".nickname, .user-name")
            if user_name:
                logger.info("[JD L1] 登录态有效")
                return True

            # 检查cookie
            cookies = await self.context.cookies()
            has_pt_key = any(c["name"] == "pt_key" for c in cookies)
            if has_pt_key:
                logger.info("[JD L1] Cookie存在（pt_key）")
                return True

            return False
        except Exception as e:
            logger.warning(f"[JD L1] 登录检查失败: {e}")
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
            logger.error(f"[JD] 登录失败: {e}")
            return False

    async def crawl_price(self, product_url: str, sku_id: Optional[str] = None) -> Dict:
        """爬取商品价格（分层策略）"""
        result = {
            "crawl_status": "failed",
            "price": None,
            "original_price": None,
            "stock_status": "unknown",
            "error_msg": None,
            "strategy_used": None,  # 记录使用的策略层
        }

        try:
            # L1: 确保登录态
            if not await self.check_login():
                result["crawl_status"] = "needs_manual"
                result["error_msg"] = "L1: 需要登录态，请手动登录或注入Cookie"
                result["strategy_used"] = "L1"
                logger.warning(f"[JD L1] 需要登录态: {product_url}")
                return result

            # L3: 尝试XHR响应捕获
            price_from_api = await self._try_xhr_capture(product_url, sku_id)
            if price_from_api:
                result.update(price_from_api)
                result["crawl_status"] = "success"
                result["strategy_used"] = "L3"
                logger.info(f"[JD L3] XHR捕获成功: ¥{result['price']}")
                return result

            # L2: 页面JS提取
            await self.page.goto(product_url, wait_until="networkidle", timeout=60000)
            await asyncio.sleep(2.0)

            # 选择SKU
            if sku_id:
                await self._select_sku(sku_id)

            price_from_js = await self._extract_price_from_page()
            if price_from_js:
                result.update(price_from_js)
                result["crawl_status"] = "success"
                result["strategy_used"] = "L2"
                logger.info(f"[JD L2] 页面提取成功: ¥{result['price']}")
                return result

            # L4: 所有策略失败，标记需要人工介入
            result["crawl_status"] = "needs_manual"
            result["error_msg"] = "L4: 所有自动化策略失败，可能遇到h5st反爬，需手动处理"
            result["strategy_used"] = "L4"
            logger.warning(f"[JD L4] 需人工介入: {product_url}")

        except Exception as e:
            result["crawl_status"] = "failed"
            result["error_msg"] = f"爬取异常: {str(e)}"
            logger.error(f"[JD] 爬取异常: {e}")

        return result

    async def _try_xhr_capture(self, product_url: str, sku_id: Optional[str] = None) -> Optional[Dict]:
        """L3: 尝试XHR响应捕获"""
        captured_prices: List[float] = []

        # 监听XHR响应
        def on_response(response):
            url = response.url
            # 检查是否是价格相关API
            if any(pattern in url for pattern in self.PRICE_API_PATTERNS):
                try:
                    if response.ok:
                        body = response.text()
                        # 尝试从响应中提取价格
                        if body:
                            # JSON响应
                            try:
                                data = json.loads(body)
                                # 京东API常见价格字段
                                for key in ["price", "pcPrice", "mPrice", "jdPrice", "salePrice"]:
                                    if key in data and isinstance(data[key], (int, float, str)):
                                        try:
                                            price = float(str(data[key]).replace(",", ""))
                                            if price > 0:
                                                captured_prices.append(price)
                                        except ValueError:
                                            pass
                            except json.JSONDecodeError:
                                pass
                except Exception as e:
                    logger.debug(f"[JD L3] 响应解析失败: {e}")

        self.page.on("response", on_response)

        # 触发请求
        try:
            await self.page.goto(product_url, wait_until="networkidle", timeout=60000)
            await asyncio.sleep(1.0)

            if sku_id:
                await self._select_sku(sku_id)
                await asyncio.sleep(0.5)

            # 移除监听器
            self.page.remove_listener("response", on_response)

            if captured_prices:
                # 返回最低价格（通常是实际售价）
                price = min(captured_prices)
                return {
                    "price": price,
                    "stock_status": "in_stock",
                }

        except Exception as e:
            logger.warning(f"[JD L3] XHR捕获失败: {e}")
            self.page.remove_listener("response", on_response)

        return None

    async def _select_sku(self, sku_id: str):
        """选择SKU规格"""
        sku_elem = await self.page.query_selector(f"[data-sku='{sku_id}']")
        if not sku_elem:
            # 尝试其他选择器
            sku_elem = await self.page.query_selector(f"a[href*='{sku_id}']")
        if sku_elem:
            await sku_elem.click()
            await self.random_delay(0.5, 1.0)

    async def _extract_price_from_page(self) -> Optional[Dict]:
        """L2: 从页面JS提取价格"""
        # JavaScript提取（京东页面动态元素多）
        price_text = await self.page.evaluate("""
            () => {
                // 方法1: 查找包含￥符号的短文本
                const elements = document.querySelectorAll('*');
                let candidates = [];
                for (const el of elements) {
                    const text = el.innerText || el.textContent;
                    if (text && (text.includes('￥') || text.includes('¥') || text.includes('￥'))) {
                        const cleanText = text.trim();
                        if (cleanText.length < 30 && /\d/.test(cleanText)) {
                            candidates.push(cleanText);
                        }
                    }
                }

                if (candidates.length > 0) {
                    candidates.sort((a, b) => a.length - b.length);
                    return candidates[0];
                }

                // 方法2: 查找data-price属性
                const priceEl = document.querySelector('[data-price]');
                if (priceEl) {
                    return priceEl.getAttribute('data-price');
                }

                return null;
            }
        """)

        if price_text:
            # 解析价格
            price_match = re.search(r'[￥¥￥]?\s*([\d.]+)', price_text.replace(",", ""))
            if price_match:
                price = float(price_match.group(1))
                if price > 0:
                    return {"price": price, "stock_status": "in_stock"}

        # 回退: CSS选择器
        for selector in self.PRICE_SELECTORS:
            price_elem = await self.page.query_selector(selector)
            if price_elem:
                text = await price_elem.inner_text()
                match = re.search(r'[\d.]+', text.replace(",", ""))
                if match:
                    return {"price": float(match.group(1)), "stock_status": "in_stock"}

        return None


def create_jd_crawler(browser_data_dir: Path, headless: bool = True) -> JDCrawler:
    return JDCrawler(browser_data_dir, headless)