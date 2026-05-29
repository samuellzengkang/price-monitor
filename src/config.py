"""统一配置管理（复用erp-ai模式）"""

from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings

PROJECT_ROOT = Path(__file__).parent.parent


class DatabaseConfig(BaseSettings):
    """数据库配置"""

    DATABASE_URL: str = "postgresql://localhost:5432/price_monitor"
    DATABASE_POOL_SIZE: int = 5
    DATABASE_MAX_OVERFLOW: int = 10

    @property
    def async_url(self) -> str:
        if "+asyncpg://" in self.DATABASE_URL:
            return self.DATABASE_URL
        return self.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://", 1)

    class Config:
        env_file = str(PROJECT_ROOT / ".env")
        env_file_encoding = "utf-8"
        extra = "ignore"


class CrawlerConfig(BaseSettings):
    """爬虫配置"""

    CRAWL_INTERVAL_HOURS: int = 4
    CRAWL_HEADLESS: bool = True
    CRAWL_DELAY_SECONDS: int = 2
    BROWSER_DATA_DIR: str = str(PROJECT_ROOT / "browser_data")
    ENABLED_PLATFORMS: str = "taobao,tmall"  # 启用平台列表（逗号分隔）

    @property
    def enabled_platforms_list(self) -> List[str]:
        """获取启用平台列表"""
        return [p.strip() for p in self.ENABLED_PLATFORMS.split(",") if p.strip()]

    class Config:
        env_file = str(PROJECT_ROOT / ".env")
        env_file_encoding = "utf-8"
        extra = "ignore"


class AlertConfig(BaseSettings):
    """告警配置"""

    # 企业微信
    WECOM_WEBHOOK_URL: str = ""

    # 飞书
    FEISHU_WEBHOOK_URL: str = ""

    # 钉钉
    DINGTALK_WEBHOOK_URL: str = ""
    DINGTALK_SECRET: str = ""  # 钉钉签名密钥（可选）

    ALERT_COOLDOWN_HOURS: int = 24

    class Config:
        env_file = str(PROJECT_ROOT / ".env")
        env_file_encoding = "utf-8"
        extra = "ignore"


class AuthConfig(BaseSettings):
    """认证配置"""

    JWT_SECRET: str  # 必填，启动时若无则fail fast
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_HOURS: int = 24

    class Config:
        env_file = str(PROJECT_ROOT / ".env")
        env_file_encoding = "utf-8"
        extra = "ignore"


class SchedulerConfig(BaseSettings):
    """调度器配置"""

    SCHEDULER_ENABLED: bool = True
    SCHEDULER_INTERVAL_HOURS: int = 6  # 默认全局调度间隔
    SCHEDULER_MAX_CONCURRENT: int = 3  # 租户并发上限（Semaphore）

    class Config:
        env_file = str(PROJECT_ROOT / ".env")
        env_file_encoding = "utf-8"
        extra = "ignore"


class AppConfig(BaseSettings):
    """应用全局配置"""

    db: DatabaseConfig = DatabaseConfig()
    crawler: CrawlerConfig = CrawlerConfig()
    alert: AlertConfig = AlertConfig()
    auth: AuthConfig  # 必填，不提供默认实例
    scheduler: SchedulerConfig = SchedulerConfig()

    # API
    API_HOST: str = "127.0.0.1"
    API_PORT: int = 8001

    class Config:
        env_file = str(PROJECT_ROOT / ".env")
        env_file_encoding = "utf-8"
        extra = "ignore"


# 单例（延迟初始化，确保JWT_SECRET必填）
def _init_config() -> AppConfig:
    """初始化配置，JWT_SECRET必填"""
    auth_config = AuthConfig()
    return AppConfig(auth=auth_config)


config = _init_config()


def get_db_config() -> DatabaseConfig:
    return config.db


def get_crawler_config() -> CrawlerConfig:
    return config.crawler


def get_alert_config() -> AlertConfig:
    return config.alert