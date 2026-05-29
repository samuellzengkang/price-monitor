"""爬虫韧性组件：重试 + 熔断 + 并发控制"""

import asyncio
import time
import logging
from dataclasses import dataclass, field
from typing import Dict, Optional, Callable, Any
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


@dataclass
class CircuitBreakerState:
    """熔断器状态"""

    failure_count: int = 0
    last_failure_time: Optional[datetime] = None
    is_open: bool = False  # 熔断器是否打开（拒绝请求）
    open_time: Optional[datetime] = None


@dataclass
class CircuitBreakerConfig:
    """熔断器配置"""

    failure_threshold: int = 5  # 触发熔断的连续失败次数
    recovery_timeout: int = 1800  # 熔断恢复时间（秒），默认30分钟


class CircuitBreaker:
    """平台级熔断器"""

    def __init__(self, platform: str, config: CircuitBreakerConfig):
        self.platform = platform
        self.config = config
        self.state = CircuitBreakerState()

    def is_available(self) -> bool:
        """检查熔断器是否可用"""
        if not self.state.is_open:
            return True

        # 检查是否到达恢复时间
        if self.state.open_time:
            elapsed = (datetime.now() - self.state.open_time).total_seconds()
            if elapsed >= self.config.recovery_timeout:
                self._reset()
                logger.info(f"[熔断器] {self.platform} 熔断恢复，重新可用")
                return True

        return False

    def record_success(self):
        """记录成功（重置失败计数）"""
        if self.state.failure_count > 0:
            self.state.failure_count = 0
            logger.debug(f"[熔断器] {self.platform} 成功，重置失败计数")

    def record_failure(self):
        """记录失败"""
        self.state.failure_count += 1
        self.state.last_failure_time = datetime.now()

        if self.state.failure_count >= self.config.failure_threshold:
            self.state.is_open = True
            self.state.open_time = datetime.now()
            logger.warning(
                f"[熔断器] {self.platform} 熔断触发！"
                f"连续失败{self.state.failure_count}次，"
                f"{self.config.recovery_timeout}秒后恢复"
            )

    def _reset(self):
        """重置熔断器"""
        self.state = CircuitBreakerState()


class RetryWithBackoff:
    """指数退避重试"""

    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 2.0,
        max_delay: float = 30.0,
    ):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay

    async def execute(
        self,
        func: Callable,
        *args,
        **kwargs,
    ) -> Any:
        """执行带重试的函数"""
        last_error = None

        for attempt in range(self.max_retries + 1):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                last_error = e

                if attempt < self.max_retries:
                    # 计算退避延迟
                    delay = min(self.base_delay * (2 ** attempt), self.max_delay)
                    logger.warning(
                        f"[重试] 第{attempt + 1}次失败: {e}, "
                        f"{delay}秒后重试"
                    )
                    await asyncio.sleep(delay)

        # 所有重试失败
        logger.error(f"[重试] 所有重试失败，共{self.max_retries + 1}次")
        raise last_error


class ConcurrencyLimiter:
    """并发控制（Semaphore）"""

    def __init__(self, max_concurrent: int = 3):
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.max_concurrent = max_concurrent

    async def acquire(self):
        """获取并发槽位"""
        await self.semaphore.acquire()
        logger.debug(f"[并发] 获取槽位，当前可用: {self.semaphore._value}")

    def release(self):
        """释放并发槽位"""
        self.semaphore.release()
        logger.debug(f"[并发] 释放槽位，当前可用: {self.semaphore._value}")

    async def execute(self, func: Callable, *args, **kwargs) -> Any:
        """在并发限制下执行"""
        await self.acquire()
        try:
            return await func(*args, **kwargs)
        finally:
            self.release()


# 全局熔断器管理
CIRCUIT_BREAKER_CONFIGS: Dict[str, CircuitBreakerConfig] = {
    "taobao": CircuitBreakerConfig(failure_threshold=5, recovery_timeout=1800),
    "tmall": CircuitBreakerConfig(failure_threshold=5, recovery_timeout=1800),
    "jd": CircuitBreakerConfig(failure_threshold=5, recovery_timeout=1800),
    "1688": CircuitBreakerConfig(failure_threshold=3, recovery_timeout=3600),
    "doudian": CircuitBreakerConfig(failure_threshold=3, recovery_timeout=3600),
    "default": CircuitBreakerConfig(failure_threshold=5, recovery_timeout=1800),
}

_circuit_breakers: Dict[str, CircuitBreaker] = {}


def get_circuit_breaker(platform: str) -> CircuitBreaker:
    """获取平台熔断器"""
    if platform not in _circuit_breakers:
        config = CIRCUIT_BREAKER_CONFIGS.get(platform, CIRCUIT_BREAKER_CONFIGS["default"])
        _circuit_breakers[platform] = CircuitBreaker(platform, config)
    return _circuit_breakers[platform]


def get_all_circuit_breaker_status() -> Dict[str, Dict]:
    """获取所有熔断器状态"""
    return {
        platform: {
            "is_open": cb.state.is_open,
            "failure_count": cb.state.failure_count,
            "last_failure": cb.state.last_failure_time.isoformat() if cb.state.last_failure_time else None,
            "open_time": cb.state.open_time.isoformat() if cb.state.open_time else None,
        }
        for platform, cb in _circuit_breakers.items()
    }