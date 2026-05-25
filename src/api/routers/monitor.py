"""监控任务API"""

from fastapi import APIRouter, BackgroundTasks
from typing import Optional
from datetime import datetime
from sqlalchemy import create_engine, text
import asyncio

from src.config import config
from src.alerts.engine import run_monitor

router = APIRouter()
engine = create_engine(config.db.DATABASE_URL)


@router.post("/run")
async def trigger_monitor(background_tasks: BackgroundTasks):
    """触发单次监控任务（后台执行）"""
    # 在后台运行监控
    background_tasks.add_task(run_monitor_background)

    return {
        "status": "started",
        "message": "监控任务已启动，正在后台执行",
        "time": datetime.now().isoformat(),
    }


async def run_monitor_background():
    """后台监控任务"""
    try:
        result = await run_monitor()
        print(f"监控完成: 成功{result['success']}, 告警{result['alerts']}")
    except Exception as e:
        print(f"监控异常: {e}")


@router.get("/status")
async def get_monitor_status():
    """获取监控状态"""
    with engine.connect() as conn:
        # 最近一次爬取时间
        last_crawl = conn.execute(text("""
            SELECT MAX(crawl_time) as last_crawl FROM price_history
        """)).scalar()

        # 监控商品数量
        products_count = conn.execute(text("""
            SELECT COUNT(*) FROM products WHERE is_active = true
        """)).scalar()

        # 今日爬取次数
        today_crawls = conn.execute(text("""
            SELECT COUNT(*) FROM price_history
            WHERE crawl_time >= CURRENT_DATE
        """)).scalar()

    return {
        "last_crawl_time": last_crawl.isoformat() if last_crawl else None,
        "active_products": products_count,
        "today_crawls": today_crawls,
        "monitor_interval_hours": config.crawler.CRAWL_INTERVAL_HOURS,
        "headless_mode": config.crawler.CRAWL_HEADLESS,
    }


@router.get("/history")
async def get_monitor_history(limit: int = 20):
    """获取监控执行历史"""
    with engine.connect() as conn:
        # 按日期分组统计
        result = conn.execute(text("""
            SELECT DATE(crawl_time) as date,
                   COUNT(*) as total_crawls,
                   COUNT(*) FILTER (WHERE crawl_status = 'success') as success_crawls,
                   COUNT(*) FILTER (WHERE crawl_status = 'failed') as failed_crawls,
                   COUNT(DISTINCT product_fk) as products_monitored
            FROM price_history
            GROUP BY DATE(crawl_time)
            ORDER BY date DESC LIMIT :limit
        """), {"limit": limit})

        return [dict(row._mapping) for row in result]