"""模型基类"""

from sqlalchemy import Column, DateTime, Boolean, func

class TimestampMixin:
    """时间戳混入"""
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)

class SoftDeleteMixin:
    """软删除混入"""
    is_active = Column(Boolean, default=True, nullable=False)