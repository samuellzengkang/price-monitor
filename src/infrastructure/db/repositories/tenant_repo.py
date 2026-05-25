"""租户数据仓库"""

from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime
from src.core.models import Tenant
from slugify import slugify

class TenantRepository:
    """租户数据操作"""

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, tenant_id: int) -> Optional[Tenant]:
        """按ID获取"""
        return self.session.query(Tenant).filter(Tenant.id == tenant_id).first()

    def get_by_slug(self, slug: str) -> Optional[Tenant]:
        """按slug获取"""
        return self.session.query(Tenant).filter(Tenant.slug == slug).first()

    def create(self, name: str) -> Tenant:
        """创建租户（自动生成slug）"""
        base_slug = slugify(name)
        # 确保slug唯一
        existing = self.get_by_slug(base_slug)
        if existing:
            base_slug = f"{base_slug}-{int(datetime.now().timestamp())}"

        tenant = Tenant(name=name, slug=base_slug)
        self.session.add(tenant)
        self.session.commit()
        return tenant

    def list_all(self) -> List[Tenant]:
        """获取所有租户"""
        return self.session.query(Tenant).filter(Tenant.is_active == True).all()