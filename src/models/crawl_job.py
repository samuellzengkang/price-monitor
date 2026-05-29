"""爬取任务模型"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .base import Base


class CrawlJob(Base):
    """爬取任务执行记录"""

    __tablename__ = "crawl_jobs"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    job_type = Column(String(20), nullable=False, default="scheduled")  # scheduled/manual/manual_single
    status = Column(String(20), nullable=False, default="pending")  # pending/running/success/failed/partial
    started_at = Column(DateTime)
    finished_at = Column(DateTime)
    products_total = Column(Integer, default=0)
    products_success = Column(Integer, default=0)
    products_failed = Column(Integer, default=0)
    alerts_triggered = Column(Integer, default=0)
    error_msg = Column(Text)
    trigger_source = Column(String(20))  # scheduler/manual/api
    created_at = Column(DateTime, nullable=False, default=lambda: __import__("datetime").datetime.now())

    # 关联
    tenant = relationship("Tenant")

    def __repr__(self):
        return f"<CrawlJob {self.id}: tenant={self.tenant_id}, status={self.status}>"

    def to_dict(self):
        """转换为字典"""
        return {
            "id": self.id,
            "tenant_id": self.tenant_id,
            "job_type": self.job_type,
            "status": self.status,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
            "products_total": self.products_total,
            "products_success": self.products_success,
            "products_failed": self.products_failed,
            "alerts_triggered": self.alerts_triggered,
            "error_msg": self.error_msg,
            "trigger_source": self.trigger_source,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }