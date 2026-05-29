"""调度器启动脚本（独立进程）"""

import asyncio
import logging
import sys
import signal
from pathlib import Path
from datetime import datetime

# 确保项目路径在sys.path中
sys.path.insert(0, str(Path(__file__).parent.parent))

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from src.config import config
from src.scheduler.jobs import all_tenants_crawl_job

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(str(Path(__file__).parent.parent / "logs" / "scheduler.log"), mode="a"),
    ],
)
logger = logging.getLogger(__name__)


class SchedulerRunner:
    """调度器运行器"""

    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.running = False

    def setup_jobs(self):
        """设置调度任务"""
        interval_hours = config.scheduler.SCHEDULER_INTERVAL_HOURS

        # 添加全局租户爬取任务
        self.scheduler.add_job(
            all_tenants_crawl_job,
            trigger=IntervalTrigger(hours=interval_hours),
            id="all_tenants_crawl",
            name="全租户价格爬取",
            max_instances=1,  # 同一时间只能运行一个实例
            coalesce=True,    # 如果错过多次，只执行一次
            misfire_grace_time=3600,  # 允许1小时的误触容忍
        )

        logger.info(f"调度任务已设置: 间隔={interval_hours}小时")

    def start(self):
        """启动调度器"""
        if not config.scheduler.SCHEDULER_ENABLED:
            logger.info("调度器已禁用（SCHEDULER_ENABLED=false）")
            return

        logger.info("=" * 50)
        logger.info("价格监控调度器启动")
        logger.info(f"调度间隔: {config.scheduler.SCHEDULER_INTERVAL_HOURS} 小时")
        logger.info(f"并发上限: {config.scheduler.SCHEDULER_MAX_CONCURRENT} 租户")
        logger.info(f"启动时间: {datetime.now().isoformat()}")
        logger.info("=" * 50)

        self.setup_jobs()
        self.scheduler.start()
        self.running = True

        # 启动后立即执行一次（可选）
        logger.info("启动时立即执行一次爬取任务...")
        asyncio.run(all_tenants_crawl_job())

    def stop(self):
        """停止调度器"""
        if self.running:
            logger.info("调度器停止...")
            self.scheduler.shutdown(wait=True)
            self.running = False
            logger.info("调度器已停止")


def main():
    """主入口"""
    # 确保logs目录存在
    logs_dir = Path(__file__).parent.parent / "logs"
    logs_dir.mkdir(exist_ok=True)

    runner = SchedulerRunner()

    # 处理信号
    def signal_handler(sig, frame):
        logger.info(f"收到信号 {sig}, 准备停止...")
        runner.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # 启动调度器
    runner.start()

    # 保持运行
    try:
        # AsyncIOScheduler需要asyncio事件循环
        asyncio.get_event_loop().run_forever()
    except (KeyboardInterrupt, SystemExit):
        runner.stop()


if __name__ == "__main__":
    main()