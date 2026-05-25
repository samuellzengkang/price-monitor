"""统一配置管理（复用erp-ai模式）"""

from pathlib import Path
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


class AppConfig(BaseSettings):
    """应用全局配置"""

    db: DatabaseConfig = DatabaseConfig()
    crawler: CrawlerConfig = CrawlerConfig()
    alert: AlertConfig = AlertConfig()

    # API
    API_HOST: str = "127.0.0.1"
    API_PORT: int = 8001

    class Config:
        env_file = str(PROJECT_ROOT / ".env")
        env_file_encoding = "utf-8"
        extra = "ignore"


# 单例
config = AppConfig()


def get_db_config() -> DatabaseConfig:
    return config.db


def get_crawler_config() -> CrawlerConfig:
    return config.crawler


def get_alert_config() -> AlertConfig:
    return config.alert