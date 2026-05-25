"""调试脚本 - 分析天猫页面价格元素"""

import asyncio
import sys
import re
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.crawlers.taobao import TaobaoCrawler
from src.config import get_crawler_config


async def debug_page():
    """调试页面元素结构"""
    config = get_crawler_config()
    browser_data_dir = Path(config.BROWSER_DATA_DIR)

    url = "https://detail.tmall.com/item.htm?id=648896378573"

    print("=" * 60)
    print("天猫页面元素调试")
    print("=" * 60)

    crawler = TaobaoCrawler(browser_data_dir, headless=False)

    try:
        await crawler.init_browser()
        print("✅ 浏览器已启动")

        await crawler.page.goto(url, wait_until="domcontentloaded", timeout=60000)
        print(f"✅ 页面已加载: {url}")

        # 等待页面渲染
        await asyncio.sleep(5)

        # 输出页面标题
        title = await crawler.page.title()
        print(f"\n页面标题: {title}")

        # 查找所有包含"价格"或"¥"的元素
        print("\n--- 搜索价格相关元素 ---")

        # 方法1: 搜索包含¥符号的元素
        price_texts = await crawler.page.evaluate("""
            () => {
                const elements = document.querySelectorAll('*');
                const results = [];
                for (const el of elements) {
                    const text = el.innerText || el.textContent;
                    if (text && (text.includes('¥') || text.includes('￥') || text.includes('价格'))) {
                        if (text.length < 100) {  // 只输出短文本
                            results.push({
                                tag: el.tagName,
                                class: el.className,
                                text: text.trim()
                            });
                        }
                    }
                }
                return results.slice(0, 20);  // 只取前20个
            }
        """)

        print(f"找到 {len(price_texts)} 个包含价格符号的元素:")
        for i, el in enumerate(price_texts):
            print(f"  [{i}] {el['tag']} class='{el['class']}' -> '{el['text']}'")

        # 方法2: 搜索class包含price的元素
        price_class_elements = await crawler.page.evaluate("""
            () => {
                const elements = document.querySelectorAll('[class*="price"], [class*="Price"]');
                const results = [];
                for (const el of elements) {
                    const text = el.innerText || el.textContent;
                    results.push({
                        tag: el.tagName,
                        class: el.className,
                        text: (text || '').trim().slice(0, 50)
                    });
                }
                return results.slice(0, 15);
            }
        """)

        print(f"\n找到 {len(price_class_elements)} 个class包含price的元素:")
        for i, el in enumerate(price_class_elements):
            print(f"  [{i}] {el['tag']} class='{el['class']}' -> '{el['text']}'")

        # 截图
        screenshot_path = browser_data_dir / "debug_screenshot.png"
        await crawler.page.screenshot(path=str(screenshot_path), full_page=True)
        print(f"\n截图已保存: {screenshot_path}")

        # 等待用户查看
        print("\n等待10秒后关闭...")
        await asyncio.sleep(10)

    except Exception as e:
        print(f"错误: {e}")

    finally:
        await crawler.close()
        print("\n✅ 调试完成")


if __name__ == "__main__":
    asyncio.run(debug_page())