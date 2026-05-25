"""添加商品到监控列表"""

import argparse
import sys
import asyncio
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import config, get_crawler_config
from src.db.product_writer import ProductWriter
from src.crawlers.taobao import TaobaoCrawler
from src.crawlers.jd import JDCrawler
from src.crawlers.alibaba import AlibabaCrawler
from src.crawlers.doudian import DoudianCrawler


PLATFORM_CRAWLERS = {
    "taobao": TaobaoCrawler,
    "tmall": TaobaoCrawler,  # 天猫使用淘宝爬虫
    "jd": JDCrawler,
    "1688": AlibabaCrawler,
    "doudian": DoudianCrawler,
}


async def add_product(
    platform: str,
    url: str,
    name: str = None,
    target_price: float = None,
    sku_id: str = None,
    headless: bool = True,
):
    """添加商品到监控列表"""

    # 验证平台
    if platform not in PLATFORM_CRAWLERS:
        print(f"❌ 不支持的平台: {platform}")
        print(f"支持的平台: {list(PLATFORM_CRAWLERS.keys())}")
        return

    print("=" * 50)
    print("添加商品到监控列表")
    print("=" * 50)
    print(f"平台: {platform}")
    print(f"URL: {url}")

    # 提取商品ID
    import re
    product_id_match = re.search(r'[?&]id=(\d+)', url)
    if not product_id_match:
        print("❌ 无法从URL提取商品ID")
        return
    product_id = product_id_match.group(1)
    print(f"商品ID: {product_id}")

    # 初始化爬虫获取商品名称和当前价格
    browser_data_dir = Path(get_crawler_config().BROWSER_DATA_DIR)

    crawler = PLATFORM_CRAWLERS[platform](browser_data_dir, headless=headless)

    try:
        await crawler.init_browser()
        print("✅ 浏览器已启动，正在获取商品信息...")

        result = await crawler.crawl_price(url, sku_id)

        if result["crawl_status"] != "success":
            print(f"❌ 爬取失败: {result['error_msg']}")
            # 如果是未登录，提示用户
            if "未找到" in str(result["error_msg"]) or "timeout" in str(result["error_msg"]).lower():
                print("提示: 请使用 --no-headless 参数手动登录后再添加")
            return

        current_price = result["price"]
        print(f"✅ 当前价格: ¥{current_price}")

        # 使用用户提供的名称或从页面获取
        if not name:
            # 尝试获取商品名称
            try:
                title = await crawler.page.title()
                # 清理标题
                name = title.split("-tmall.com")[0].split("-淘宝")[0].strip()[:200]
                print(f"商品名称: {name}")
            except:
                name = f"{platform}_{product_id}"

        await crawler.close()

    except Exception as e:
        print(f"❌ 爬虫错误: {e}")
        await crawler.close()
        return

    # 写入数据库
    print("\n写入数据库...")
    writer = ProductWriter(config.db.DATABASE_URL)

    product_data = {
        "platform": platform,
        "product_id": product_id,
        "product_url": url,
        "product_name": name,
        "sku_id": sku_id,
        "target_price": target_price,
        "is_active": True,
    }

    try:
        product = writer.upsert_product(product_data)
        print(f"✅ 商品已入库 (ID: {product.id})")

        # 记录首次价格
        writer.add_price_history(product.id, current_price)
        print(f"✅ 价格历史已记录: ¥{current_price}")

        print("\n" + "=" * 50)
        print("商品添加成功！")
        print("=" * 50)
        print(f"ID: {product.id}")
        print(f"平台: {platform}")
        print(f"名称: {name}")
        print(f"当前价格: ¥{current_price}")
        print(f"目标价格: ¥{target_price if target_price else '未设置'}")
        print(f"状态: 监控中")
        print("=" * 50)

    except Exception as e:
        print(f"❌ 数据库写入失败: {e}")


def main():
    parser = argparse.ArgumentParser(description="添加商品到价格监控列表")
    parser.add_argument("--platform", required=True, help="平台: taobao/tmall/jd/1688/doudian")
    parser.add_argument("--url", required=True, help="商品URL")
    parser.add_argument("--name", help="商品名称（可选，自动从页面获取）")
    parser.add_argument("--target-price", type=float, help="目标价格（可选）")
    parser.add_argument("--sku-id", help="SKU ID（可选）")
    parser.add_argument("--no-headless", action="store_true", help="显示浏览器窗口（用于登录）")

    args = parser.parse_args()

    asyncio.run(add_product(
        platform=args.platform,
        url=args.url,
        name=args.name,
        target_price=args.target_price,
        sku_id=args.sku_id,
        headless=not args.no_headless,
    ))


if __name__ == "__main__":
    main()