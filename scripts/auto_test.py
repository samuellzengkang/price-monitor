"""自动等待测试爬虫 - 等待用户登录后自动爬取"""

import asyncio
import sys
import re
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.crawlers.taobao import TaobaoCrawler
from src.config import get_crawler_config


async def auto_test():
    """自动测试 - 等待120秒让用户登录"""
    config = get_crawler_config()
    browser_data_dir = Path(config.BROWSER_DATA_DIR)

    # 天猫商品URL
    url = "https://detail.tmall.com/item.htm?id=648896378573"

    print("=" * 50)
    print("价格监控爬虫自动测试")
    print("=" * 50)
    print(f"商品URL: {url}")
    print("说明: 浏览器窗口将打开，请在120秒内完成登录")
    print("=" * 50)

    crawler = TaobaoCrawler(browser_data_dir, headless=False)

    try:
        await crawler.init_browser()
        print("✅ 浏览器已启动")

        # 访问商品页
        print("访问商品页...")
        await crawler.page.goto(url, wait_until="load", timeout=60000)

        # 等待30秒让用户确认登录
        print("\n等待30秒... 请确认浏览器中已登录天猫账号")
        for i in range(30, 0, -1):
            print(f"  剩余 {i} 秒...", end="\r")
            await asyncio.sleep(1)

        print("\n\n开始爬取价格...")

        # 尝试多种方式获取价格
        result = await crawler.crawl_price(url)

        # 输出结果
        print("\n" + "=" * 50)
        print(f"爬取结果 [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}]")
        print("=" * 50)
        print(f"状态: {result['crawl_status']}")
        if result['crawl_status'] == 'success':
            print(f"价格: ¥{result['price']}")
            if result.get('original_price'):
                print(f"原价: ¥{result['original_price']}")
            print(f"库存: {result.get('stock_status', 'unknown')}")
        else:
            print(f"错误: {result.get('error_msg', '未知错误')}")

        # 截图保存
        screenshot_path = browser_data_dir / "test_screenshot.png"
        await crawler.page.screenshot(path=str(screenshot_path))
        print(f"\n截图已保存: {screenshot_path}")

        print("=" * 50)

    except Exception as e:
        print(f"\n错误: {e}")

    finally:
        await crawler.close()
        print("\n✅ 测试完成")


if __name__ == "__main__":
    asyncio.run(auto_test())