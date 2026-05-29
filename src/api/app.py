"""FastAPI应用入口（多租户SaaS）"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from sqlalchemy import text

from src.config import config, PROJECT_ROOT
from src.api.middleware import TenantRateLimitMiddleware
from src.api.routers import auth, products, prices, alerts, monitor, stats, platforms, settings, billing, analytics, advisor
from src.infrastructure.db.session import get_db

# 创建应用
app = FastAPI(
    title="价格监控SaaS API",
    description="电商商品价格监控多租户平台",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 限流中间件
app.add_middleware(TenantRateLimitMiddleware)

# 路由
app.include_router(auth.router, prefix="/api/auth", tags=["认证"])
app.include_router(products.router, prefix="/api/products", tags=["商品"])
app.include_router(prices.router, prefix="/api/prices", tags=["价格"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["告警"])
app.include_router(monitor.router, prefix="/api/monitor", tags=["监控"])
app.include_router(stats.router, prefix="/api/stats", tags=["统计"])
app.include_router(platforms.router, prefix="/api/platforms", tags=["平台"])
app.include_router(settings.router, prefix="/api/settings", tags=["设置"])
app.include_router(billing.router, prefix="/api/billing", tags=["计费"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["分析"])
app.include_router(advisor.router, prefix="/api/advisor", tags=["定价建议"])

# 静态文件
web_dir = PROJECT_ROOT / "web"
if web_dir.exists():
    app.mount("/static", StaticFiles(directory=str(web_dir)), name="static")
    css_dir = web_dir / "css"
    js_dir = web_dir / "js"
    if css_dir.exists():
        app.mount("/css", StaticFiles(directory=str(css_dir)), name="css")
    if js_dir.exists():
        app.mount("/js", StaticFiles(directory=str(js_dir)), name="js")

# 页面路由
@app.get("/")
async def dashboard():
    """Dashboard页面"""
    dashboard_path = web_dir / "dashboard.html"
    if dashboard_path.exists():
        return FileResponse(str(dashboard_path))
    return {"message": "Dashboard not found"}

@app.get("/login")
async def login_page():
    """登录页面"""
    login_path = web_dir / "login.html"
    if login_path.exists():
        return FileResponse(str(login_path))
    return {"message": "Login page not found"}

@app.get("/register")
async def register_page():
    """注册页面"""
    register_path = web_dir / "register.html"
    if register_path.exists():
        return FileResponse(str(register_path))
    return {"message": "Register page not found"}


# 健康检查端点（Kubernetes探针）
@app.get("/health")
async def health_check():
    """服务健康检查（无需认证）"""
    return {"status": "ok", "service": "price-monitor-api"}


@app.get("/ready")
async def readiness_check():
    """就绪检查（检查DB连接）"""
    try:
        # 快速DB连接检查
        from sqlalchemy import create_engine
        engine = create_engine(config.db.DATABASE_URL)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ready", "db": "up"}
    except Exception as e:
        return {"status": "not_ready", "db": "down", "error": str(e)}