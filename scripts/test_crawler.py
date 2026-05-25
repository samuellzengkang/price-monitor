"""爬虫测试脚本"""

import argparse
import asyncio
import logging
import sys
from pathlib import Path
from datetime import datetime

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import get_crawler_config
from src.crawlers.taobao import TaobaoCrawler
from src.crawlers.jd import JDCrawler
from src.crawlers.alibaba import AlibabaCrawler
from src.crawlers.doudian import DoudianCrawler

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


PLATFORM_CRAWLERS = {
    "taobao": TaobaoCrawler,
    "jd": JDCrawler,
    "1688": AlibabaCrawler,
    "doudian": DoudianCrawler,
}


async def test_crawler(platform: str, url: str, sku_id: str = None, headless: bool = False):
    """测试单个爬虫"""
    crawler_config = get_crawler_config()
    browser_data_dir = Path(crawler_config.BROWSER_DATA_DIR)

    crawler_class = PLATFORM_CRAWLERS.get(platform)
    if not crawler_class:
        logger.error(f"不支持的平台: {platform}")
        return None

    crawler = crawler_class(browser_data_dir, headless=headless)

    try:
        await crawler.init_browser()
        logger.info(f"[{platform}] 浏览器初始化完成")

        # 检查登录
        is_logged_in = await crawler.check_login()
        if not is_logged_in:
            logger.warning(f"[{platform}] 未登录，请手动登录...")
            if not headless:
                await crawler.login_interactive()
            else:
                logger.error("headless模式下无法交互登录，请使用 --no-headless 参数")
                return None

        # 爬取价格
        result = await crawler.crawl_price(url, sku_id)

        # 输出结果
        print("\n" + "=" * 50)
        print(f"爬取结果 [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}]")
        print("=" * 50)
        print(f"平台: {platform}")
        print(f"URL: {url}")
        print(f"状态: {result['crawl_status']}")
        if result['crawl_status'] == 'success':
            print(f"价格: ¥{result['price']}")
            if result['original_price']:
                print(f"原价: ¥{result['original_price']}")
            print(f"库存: {result['stock_status']}")
        else:
            print(f"错误: {result['error_msg']}")
        print("=" * 50)

        return result

    finally:
        await crawler.close()


async def test_all_platforms(headless: bool = False):
    """测试所有平台"""
    # 示例URL（需要替换为实际商品）
    test_urls = {
        "taobao": "https://item.taobao.com/item.htm?id=567890123",  # 替换为实际ID
        "jd": "https://item.jd.com/100012345.html",  # 替换为实际ID
        "1688": "https://detail.1688.com/offer/123456789.html",  # 替换为实际ID
        "doudian": "https://fxg.jinritemai.com/product/detail?id=123456",  # 替换为实际ID
    }

    results = {}
    for platform, url in test_urls.items():
        logger.info(f"测试 {platform}...")
        result = await test_crawler(platform, url, headless=headless)
        results[platform] = result

    return results


def main():
    parser = argparse.ArgumentParser(description="价格爬虫测试")
    parser.add_argument("--platform", choices=["taobao", "jd", "1688", "doudian", "all"], required=True)
    parser.add_argument("--url", help="商品URL（单平台测试必需）")
    parser.add_argument("--sku-id", help="SKU ID（可选）")
    parser.add_argument("--no-headless", action="store_true", help="显示浏览器窗口（便于登录）")

    args = parser.parse_args()

    headless = not args.no_headless

    if args.platform == "all":
        asyncio.run(test_all_platforms(headless))
    else:
        if not args.url:
            logger.error("单平台测试需要指定 --url 参数")
            return
        asyncio.run(test_crawler(args.platform, args.url, args.sku_id, headless))


if __name__ == "__main__":
    main()