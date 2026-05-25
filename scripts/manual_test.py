"""手动测试爬虫 - 用户可控制登录时间"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.crawlers.taobao import TaobaoCrawler
from src.config import get_crawler_config


async def manual_test():
    """手动测试 - 用户可在浏览器中登录"""
    config = get_crawler_config()
    browser_data_dir = Path(config.BROWSER_DATA_DIR)

    # 天猫商品URL
    url = "https://detail.tmall.com/item.htm?id=648896378573"

    print("=" * 50)
    print("价格监控爬虫手动测试")
    print("=" * 50)
    print(f"商品URL: {url}")
    print("说明: 浏览器窗口将打开，请手动登录天猫账号")
    print("=" * 50)

    crawler = TaobaoCrawler(browser_data_dir, headless=False)

    try:
        await crawler.init_browser()
        print("✅ 浏览器已启动")

        # 直接访问商品页，让用户看到登录状态
        print("访问商品页...")
        await crawler.page.goto(url, wait_until="load", timeout=60000)

        # 检查是否需要登录
        print("\n请检查浏览器窗口：")
        print("  1. 如果已登录，价格将直接显示")
        print("  2. 如果未登录，请手动登录天猫账号")
        print("  3. 登录完成后，按Enter键继续...")

        # 等待用户输入
        input("\n按Enter键继续爬取价格...")

        # 尝试多种方式获取价格
        print("\n开始爬取价格...")

        # 方法1: 直接从页面元素获取
        price_elements = await crawler.page.query_selector_all("[class*='price']")
        print(f"找到 {len(price_elements)} 个价格相关元素")

        for i, elem in enumerate(price_elements[:5]):
            try:
                text = await elem.inner_text()
                if text and any(c.isdigit() for c in text):
                    print(f"  元素{i}: {text[:50]}")
            except:
                pass

        # 方法2: 获取页面标题
        title = await crawler.page.title()
        print(f"\n页面标题: {title}")

        # 方法3: 截图保存
        screenshot_path = browser_data_dir / "test_screenshot.png"
        await crawler.page.screenshot(path=str(screenshot_path))
        print(f"\n截图已保存: {screenshot_path}")

        # 等待用户查看
        input("\n按Enter键关闭浏览器...")

    except Exception as e:
        print(f"错误: {e}")
        input("\n按Enter键关闭浏览器...")

    finally:
        await crawler.close()
        print("\n✅ 测试完成")


if __name__ == "__main__":
    asyncio.run(manual_test())