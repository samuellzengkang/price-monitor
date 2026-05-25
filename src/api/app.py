"""FastAPI应用入口（多租户SaaS）"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

from src.config import config, PROJECT_ROOT
from src.api.middleware import TenantRateLimitMiddleware
from src.api.routers import auth, products, prices, alerts, monitor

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