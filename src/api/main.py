"""FastAPI主应用

价格监控API服务 + Web Dashboard
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from datetime import datetime

from src.config import config, PROJECT_ROOT

# 创建应用
app = FastAPI(
    title="价格监控API",
    description="电商商品价格监控API服务",
    version="0.3.0",
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 导入路由
from src.api.routers import products, prices, alerts, monitor

app.include_router(products.router, prefix="/api/products", tags=["商品"])
app.include_router(prices.router, prefix="/api/prices", tags=["价格"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["告警"])
app.include_router(monitor.router, prefix="/api/monitor", tags=["监控"])

# 静态文件服务（Dashboard）
web_dir = PROJECT_ROOT / "web"
if web_dir.exists():
    app.mount("/static", StaticFiles(directory=str(web_dir)), name="static")


@app.get("/")
async def root():
    """根路径 - 返回Dashboard"""
    dashboard_path = web_dir / "dashboard.html"
    if dashboard_path.exists():
        return FileResponse(str(dashboard_path))
    return {
        "name": "价格监控API",
        "version": "0.3.0",
        "status": "running",
        "dashboard": "/static/dashboard.html",
    }


@app.get("/api/health")
async def health():
    """健康检查"""
    return {"status": "healthy", "time": datetime.now().isoformat()}


@app.get("/api/stats")
async def stats():
    """统计信息"""
    from sqlalchemy import create_engine, text
    engine = create_engine(config.db.DATABASE_URL)

    with engine.connect() as conn:
        products_count = conn.execute(text("SELECT COUNT(*) FROM products WHERE is_active = true")).scalar()
        price_history_count = conn.execute(text("SELECT COUNT(*) FROM price_history")).scalar()
        alert_rules_count = conn.execute(text("SELECT COUNT(*) FROM alert_rules WHERE is_active = true")).scalar()

    return {
        "products": products_count,
        "price_history": price_history_count,
        "alert_rules": alert_rules_count,
        "configured_platforms": ["taobao", "tmall", "jd", "1688", "doudian"],
    }