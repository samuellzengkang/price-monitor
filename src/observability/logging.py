"""结构化日志配置"""

import logging
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict


class JSONFormatter(logging.Formatter):
    """JSON格式日志Formatter"""

    def format(self, record: logging.LogRecord) -> str:
        log_data: Dict[str, Any] = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # 添加额外字段（如果存在）
        if hasattr(record, "tenant_id"):
            log_data["tenant_id"] = record.tenant_id
        if hasattr(record, "product_id"):
            log_data["product_id"] = record.product_id
        if hasattr(record, "platform"):
            log_data["platform"] = record.platform
        if hasattr(record, "duration_ms"):
            log_data["duration_ms"] = record.duration_ms
        if hasattr(record, "crawl_status"):
            log_data["crawl_status"] = record.crawl_status
        if hasattr(record, "job_id"):
            log_data["job_id"] = record.job_id

        # 异常信息
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_data)


def setup_logging(json_format: bool = False, log_file: str = None):
    """配置日志"""
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    # 清除现有handlers
    root_logger.handlers.clear()

    # 选择formatter
    if json_format:
        formatter = JSONFormatter()
    else:
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        )

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # File handler（可选）
    if log_file:
        file_handler = logging.FileHandler(log_file, mode="a")
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)


def log_with_context(logger: logging.Logger, level: int, message: str, **context):
    """带上下文的日志记录"""
    extra = {}
    for key, value in context.items():
        extra[key] = value
    logger.log(level, message, extra=extra)