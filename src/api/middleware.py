"""API限流中间件"""

from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from collections import defaultdict
from datetime import datetime, timedelta
import threading
from typing import Dict, List

from src.core.security import verify_token


class TenantRateLimitMiddleware(BaseHTTPMiddleware):
    """租户级API限流"""

    RATE_LIMITS = {
        "/api/products": 60,      # 商品操作：60次/分钟
        "/api/prices": 100,       # 价格查询：100次/分钟
        "/api/alerts": 30,        # 告警配置：30次/分钟
        "/api/monitor/run": 10,   # 监控触发：10次/小时（特殊处理）
        "default": 120,           # 默认：120次/分钟
    }

    # monitor特殊限制：10次/小时
    MONITOR_HOUR_LIMIT = 10

    # 内存计数器：{tenant_id: {path: [timestamps]}}
    _counters: Dict[int, Dict[str, List[datetime]]] = defaultdict(lambda: defaultdict(list))
    _lock = threading.Lock()

    def get_limit(self, path: str) -> int:
        """获取路径对应的限流值"""
        for pattern, limit in self.RATE_LIMITS.items():
            if pattern != "default" and path.startswith(pattern):
                return limit
        return self.RATE_LIMITS["default"]

    def check_rate_limit(self, tenant_id: int, path: str) -> tuple[bool, int]:
        """检查是否超过限流，返回(是否允许, 当前计数)"""
        now = datetime.now()

        # monitor/run特殊处理：按小时限流
        if path == "/api/monitor/run":
            window_start = now - timedelta(hours=1)
            with self._lock:
                # 清理过期记录
                self._counters[tenant_id][path] = [
                    ts for ts in self._counters[tenant_id][path]
                    if ts > window_start
                ]
                current_count = len(self._counters[tenant_id][path])
                if current_count >= self.MONITOR_HOUR_LIMIT:
                    return False, current_count
                self._counters[tenant_id][path].append(now)
                return True, current_count + 1

        # 默认：按分钟限流
        window_start = now - timedelta(minutes=1)
        with self._lock:
            # 清理过期记录
            self._counters[tenant_id][path] = [
                ts for ts in self._counters[tenant_id][path]
                if ts > window_start
            ]
            current_count = len(self._counters[tenant_id][path])
            limit = self.get_limit(path)

            if current_count >= limit:
                return False, current_count

            # 记录本次请求
            self._counters[tenant_id][path].append(now)
            return True, current_count + 1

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
            token = auth_header[7:]
            payload = verify_token(token)
            if payload and "tenant_id" in payload:
                tenant_id = payload["tenant_id"]
                # 检查限流
                allowed, count = self.check_rate_limit(tenant_id, path)
                if not allowed:
                    limit = self.MONITOR_HOUR_LIMIT if path == "/api/monitor/run" else self.get_limit(path)
                    return JSONResponse(
                        status_code=429,
                        content={
                            "detail": f"Rate limit exceeded. Limit: {limit}, Current: {count}",
                            "tenant_id": tenant_id,
                            "path": path
                        }
                    )
            return await call_next(request)

        # 无认证请求：允许通过（会被认证依赖拦截）
        return await call_next(request)