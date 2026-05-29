"""监控任务API（多租户）"""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime

from src.api.deps import get_current_tenant
from src.infrastructure.db.session import get_db
from src.infrastructure.db.repositories.product_repo import ProductRepository
from src.core.models import Tenant
from src.alerts.engine import PriceMonitorEngine

router = APIRouter()


@router.post("/run")
async def trigger_monitor(
    background_tasks: BackgroundTasks,
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """触发单次监控任务（租户隔离）"""
    # 验证租户有活跃商品
    repo = ProductRepository(db)
    count = repo.count_by_tenant(tenant.id)
    if count == 0:
        raise HTTPException(status_code=400, detail="租户无活跃商品")

    # 在后台运行监控（租户隔离，API触发）
    background_tasks.add_task(run_monitor_background, tenant.id, "api")

    return {
        "status": "started",
        "message": f"监控任务已启动，正在处理 {count} 个商品",
        "tenant_id": tenant.id,
        "time": datetime.now().isoformat(),
    }


async def run_monitor_background(tenant_id: int, trigger_source: str = "api"):
    """后台监控任务（租户隔离）"""
    try:
        engine = PriceMonitorEngine()
        result = await engine.monitor_all_products(tenant_id=tenant_id, trigger_source=trigger_source)
        print(f"监控完成[tenant={tenant_id}]: 成功{result['success']}, 告警{result['alerts']}, job_id={result.get('job_id')}")
    except Exception as e:
        print(f"监控异常[tenant={tenant_id}]: {e}")


@router.get("/status")
async def get_monitor_status(
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    """获取监控状态（租户隔离）"""
    from src.config import config

    # 最近一次爬取时间（租户范围）
    last_crawl = db.execute(text("""
        SELECT MAX(h.crawl_time) as last_crawl
        FROM price_history h
        JOIN products p ON h.product_fk = p.id
        WHERE p.tenant_id = :tenant_id
    """), {"tenant_id": tenant.id}).scalar()

    # 监控商品数量（租户范围）
    products_count = db.execute(text("""
        SELECT COUNT(*) FROM products
        WHERE tenant_id = :tenant_id AND is_active = true
    """), {"tenant_id": tenant.id}).scalar()

    # 今日爬取次数（租户范围）
    today_crawls = db.execute(text("""
        SELECT COUNT(*) FROM price_history h
        JOIN products p ON h.product_fk = p.id
        WHERE p.tenant_id = :tenant_id
            AND h.crawl_time >= CURRENT_DATE
    """), {"tenant_id": tenant.id}).scalar()

    return {
        "last_crawl_time": last_crawl.isoformat() if last_crawl else None,
        "active_products": products_count,
        "today_crawls": today_crawls,
        "monitor_interval_hours": config.crawler.CRAWL_INTERVAL_HOURS,
        "headless_mode": config.crawler.CRAWL_HEADLESS,
        "tenant_id": tenant.id,
    }


@router.get("/history")
async def get_monitor_history(
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    limit: int = Query(20, ge=1, le=100),
):
    """获取监控执行历史（按日聚合）"""
    result = db.execute(text("""
        SELECT DATE(h.crawl_time) as date,
               COUNT(*) as total_crawls,
               COUNT(*) FILTER (WHERE h.crawl_status = 'success') as success_crawls,
               COUNT(*) FILTER (WHERE h.crawl_status = 'failed') as failed_crawls,
               COUNT(DISTINCT h.product_fk) as products_monitored
        FROM price_history h
        JOIN products p ON h.product_fk = p.id
        WHERE p.tenant_id = :tenant_id
        GROUP BY DATE(h.crawl_time)
        ORDER BY date DESC
        LIMIT :limit
    """), {"tenant_id": tenant.id, "limit": limit})

    return [dict(row._mapping) for row in result]


@router.get("/jobs")
async def get_crawl_jobs(
    tenant: Tenant = Depends(get_current_tenant),
    db: Session = Depends(get_db),
    limit: int = Query(20, ge=1, le=100),
    status: str = Query(None, description="筛选状态: pending/running/success/failed/partial"),
):
    """获取爬取任务记录（job级别明细）"""
    sql = """
        SELECT j.id, j.job_type, j.status, j.started_at, j.finished_at,
               j.products_total, j.products_success, j.products_failed,
               j.alerts_triggered, j.error_msg, j.trigger_source
        FROM crawl_jobs j
        WHERE j.tenant_id = :tenant_id
    """
    params = {"tenant_id": tenant.id, "limit": limit}

    if status:
        sql += " AND j.status = :status"
        params["status"] = status

    sql += " ORDER BY j.started_at DESC LIMIT :limit"

    result = db.execute(text(sql), params)
    jobs = [dict(row._mapping) for row in result]

    # 格式化时间字段
    for job in jobs:
        if job["started_at"]:
            job["started_at"] = job["started_at"].isoformat()
        if job["finished_at"]:
            job["finished_at"] = job["finished_at"].isoformat()

    return jobs