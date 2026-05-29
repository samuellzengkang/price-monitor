"""调度器任务定义"""

import asyncio
import logging
from datetime import datetime
from typing import List, Dict

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from src.config import config, PROJECT_ROOT
from src.alerts.engine import run_monitor

logger = logging.getLogger(__name__)


async def tenant_crawl_job(tenant_id: int, tenant_name: str):
    """单个租户的爬取任务"""
    logger.info(f"开始租户爬取: {tenant_name} (id={tenant_id})")
    try:
        result = await run_monitor(tenant_id=tenant_id)
        logger.info(
            f"租户爬取完成: {tenant_name} - "
            f"成功{result['success']}, 失败{result['failed']}, 告警{result['alerts']}"
        )
        return result
    except Exception as e:
        logger.error(f"租户爬取异常: {tenant_name} - {e}")
        return {"success": 0, "failed": 0, "alerts": 0, "error": str(e)}


async def all_tenants_crawl_job():
    """爬取所有活跃租户"""
    db_url = config.db.DATABASE_URL
    engine = create_engine(db_url)
    Session = sessionmaker(bind=engine)

    with Session() as session:
        # 获取所有活跃租户及其爬取配置
        result = session.execute(text("""
            SELECT t.id, t.name, t.config
            FROM tenants t
            WHERE t.is_active = true
        """))
        tenants = [dict(row._mapping) for row in result]

    if not tenants:
        logger.info("无活跃租户，跳过本次调度")
        return

    logger.info(f"本次调度处理 {len(tenants)} 个租户")

    # 使用Semaphore控制并发（防止Playwright打满内存）
    max_concurrent = config.scheduler.SCHEDULER_MAX_CONCURRENT
    semaphore = asyncio.Semaphore(max_concurrent)

    async def crawl_with_semaphore(tenant: Dict):
        async with semaphore:
            return await tenant_crawl_job(tenant["id"], tenant["name"])

    # 并发执行所有租户爬取
    results = await asyncio.gather(
        *[crawl_with_semaphore(t) for t in tenants],
        return_exceptions=True
    )

    # 统计汇总
    total_success = sum(r.get("success", 0) if isinstance(r, dict) else 0 for r in results)
    total_failed = sum(r.get("failed", 0) if isinstance(r, dict) else 0 for r in results)
    total_alerts = sum(r.get("alerts", 0) if isinstance(r, dict) else 0 for r in results)

    logger.info(
        f"本次调度汇总: 成功{total_success}, 失败{total_failed}, 告警{total_alerts}"
    )


def get_tenant_interval(tenant_config: Dict) -> int:
    """获取租户的爬取间隔（从JSONB配置读取）"""
    if tenant_config and "crawl_interval_hours" in tenant_config:
        return tenant_config["crawl_interval_hours"]
    return config.scheduler.SCHEDULER_INTERVAL_HOURS