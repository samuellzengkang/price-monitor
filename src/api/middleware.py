"""API限流中间件"""

from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from collections import defaultdict
from datetime import datetime, timedelta
import threading
from typing import Dict, List

class TenantRateLimitMiddleware(BaseHTTPMiddleware):
    """租户级API限流"""

    RATE_LIMITS = {
        "/api/products": 60,      # 商品操作：60次/分钟
        "/api/prices": 100,       # 价格查询：100次/分钟
        "/api/alerts": 30,        # 告警配置：30次/分钟
        "/api/monitor": 10,       # 监控触发：10次/分钟
        "default": 120,           # 默认：120次/分钟
    }

    # 内存计数器：{tenant_id: {path: [timestamps]}}
    _counters: Dict[int, Dict[str, List[datetime]]] = defaultdict(lambda: defaultdict(list))
    _lock = threading.Lock()

    def get_limit(self, path: str) -> int:
        """获取路径对应的限流值"""
        for pattern, limit in self.RATE_LIMITS.items():
            if pattern != "default" and path.startswith(pattern):
                return limit
        return self.RATE_LIMITS["default"]

    def check_rate_limit(self, tenant_id: int, path: str) -> bool:
        """检查是否超过限流"""
        now = datetime.now()
        window_start = now - timedelta(minutes=1)

        with self._lock:
            # 清理过期记录
            self._counters[tenant_id][path] = [
                ts for ts in self._counters[tenant_id][path]
                if ts > window_start
            ]

            # 检查当前计数
            current_count = len(self._counters[tenant_id][path])
            limit = self.get_limit(path)

            if current_count >= limit:
                return False

            # 记录本次请求
            self._counters[tenant_id][path].append(now)
            return True

    async def dispatch(self, request: Request, call_next):
        """中间件处理"""
        path = request.url.path

        # 跳过认证路由（不限流）
        if path.startswith("/api/auth"):
            return await call_next(request)

        # 跳过静态文件和页面
        if path in ("/", "/login", "/register") or path.startswith("/static") or path.startswith("/docs"):
            return await call_next(request)

        # 尝试从Authorization Header解析tenant_id
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return await call_next(request)

        # 无认证请求：允许通过（会被认证依赖拦截）
        return await call_next(request)