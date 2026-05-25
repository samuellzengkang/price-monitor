"""京东页面价格元素深度调试脚本"""

import asyncio
from pathlib import Path
from playwright.async_api import async_playwright


async def debug_jd_price():
    playwright = await async_playwright().start()
    browser_data_dir = Path("~/price-monitor/browser_data/jd").expanduser()
    browser_data_dir.mkdir(parents=True, exist_ok=True)

    context = await playwright.chromium.launch_persistent_context(
        user_data_dir=str(browser_data_dir),
        headless=False,
        viewport={"width": 1280, "height": 800},
        locale="zh-CN",
    )
    page = await context.new_page()

    await page.goto('https://item.jd.com/100209268193.html', wait_until='domcontentloaded', timeout=60000)
    print('页面加载完成，等待10秒让动态价格渲染...')
    await asyncio.sleep(10.0)

    price_html = await page.evaluate("""
        () => {
            const results = [];

            const summaryPrice = document.querySelector('.summary-price-wrap');
            if (summaryPrice) {
                results.push({type: 'SUMMARY_PRICE', html: summaryPrice.outerHTML});
            }

            const seckillElements = document.querySelectorAll('[class*="seckill"], [class*="Seckill"]');
            for (const el of seckillElements) {
                if (el.innerText.trim()) {
                    results.push({type: 'SECKILL', className: el.className, text: el.innerText.trim().substring(0, 100)});
                }
            }

            const jPrice = document.querySelector('.J-p-price');
            if (jPrice) {
                results.push({type: 'J-P-PRICE', html: jPrice.outerHTML});
            }

            const spans = document.querySelectorAll('span');
            for (const span of spans) {
                const text = span.innerText || '';
                if (/\\d{4,}/.test(text) && text.length < 20) {
                    results.push({type: 'SPAN_NUM', text: text.trim()});
                }
            }

            const priceWrap = document.querySelector('.p-price');
            if (priceWrap) {
                results.push({type: 'P-PRICE', html: priceWrap.outerHTML.substring(0, 500)});
            }

            const allText = document.body.innerText;
            if (allText.includes('8999') || allText.includes('9999')) {
                const regex = /(￥|¥)?(\\d{4})/g;
                let matches = [];
                let match;
                while ((match = regex.exec(allText)) !== null) {
                    matches.push(match[0]);
                }
                results.push({type: 'BODY_MATCHES', matches: matches.slice(0, 20)});
            }

            return results;
        }
    """)

    print('\n=== JD页面价格元素深度分析 ===')
    for item in price_html:
        if item['type'] == 'SUMMARY_PRICE':
            print('\n【价格汇总区域HTML】')
            print(item['html'])
        elif item['type'] == 'SECKILL':
            print(f'\n【秒杀元素】Class: {item["className"]}')
            print(f'Text: {item["text"]}')
        elif item['type'] == 'J-P-PRICE':
            print('\n【J-p-price HTML】')
            print(item['html'])
        elif item['type'] == 'SPAN_NUM':
            print(f'\n【包含数字的span】Text: {item["text"]}')
        elif item['type'] == 'P-PRICE':
            print('\n【p-price区域HTML】')
            print(item['html'])
        elif item['type'] == 'BODY_MATCHES':
            print(f'\n【页面匹配的价格数字】{item["matches"]}')

    await page.screenshot(path='/Users/luzengkang/price-monitor/logs/jd_price_debug.png')
    print('\n截图已保存到 logs/jd_price_debug.png')

    await context.close()
    await playwright.stop()


if __name__ == '__main__':
    asyncio.run(debug_jd_price())
