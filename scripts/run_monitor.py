"""运行价格监控

手动触发或定时调度价格监控任务
"""

import argparse
import sys
import asyncio
import logging
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.alerts.engine import run_monitor

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def main():
    parser = argparse.ArgumentParser(description="运行价格监控")
    parser.add_argument("--once", action="store_true", help="单次运行")
    parser.add_argument("--interval", type=int, default=4, help="定时运行间隔(小时)")
    args = parser.parse_args()

    print("=" * 60)
    print("价格监控引擎")
    print("=" * 60)
    print(f"启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    if args.once:
        # 单次运行
        print("模式: 单次监控")
        result = await run_monitor()

        print("\n" + "=" * 60)
        print("监控结果")
        print("=" * 60)
        print(f"监控商品: {result['total']}")
        print(f"成功爬取: {result['success']}")
        print(f"爬取失败: {result['failed']}")
        print(f"触发告警: {result['alerts']}")

        if result['alert_details']:
            print("\n告警详情:")
            for alert in result['alert_details']:
                print(f"  - {alert['product_name'][:30]}: {alert['message']}")

        print("=" * 60)

    else:
        # 定时运行
        print(f"模式: 定时监控 (间隔{args.interval}小时)")
        print("提示: 按 Ctrl+C 停止")

        while True:
            try:
                logger.info("开始监控周期...")
                result = await run_monitor()
                logger.info(f"监控完成: 成功{result['success']}, 告警{result['alerts']}")

                # 等待下一周期
                wait_seconds = args.interval * 3600
                logger.info(f"等待 {args.interval} 小时后进行下一轮监控...")
                await asyncio.sleep(wait_seconds)

            except KeyboardInterrupt:
                print("\n监控已停止")
                break
            except Exception as e:
                logger.error(f"监控异常: {e}")
                await asyncio.sleep(60)  # 异常后等待1分钟再重试


if __name__ == "__main__":
    asyncio.run(main())