"""Tenant和User模型"""

from sqlalchemy import Column, Integer, String, ForeignKey, JSON, DateTime
from sqlalchemy.orm import relationship
from src.models.base import Base
from src.core.models_base import TimestampMixin, SoftDeleteMixin

class Tenant(Base, TimestampMixin, SoftDeleteMixin):
    """租户模型"""
    __tablename__ = "tenants"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    slug = Column(String(50), unique=True, nullable=False)
    config = Column(JSON, default={})

    # 关联
    users = relationship("User", back_populates="tenant")
    products = relationship("Product", back_populates="tenant")

    def __repr__(self):
        return f"<Tenant {self.slug}: {self.name}>"

class User(Base, TimestampMixin, SoftDeleteMixin):
    """用户模型"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(200), nullable=False)
    role = Column(String(20), default="member")
    last_login = Column(DateTime)

    # 关联
    tenant = relationship("Tenant", back_populates="users")

    def __repr__(self):
        return f"<User {self.email}>"