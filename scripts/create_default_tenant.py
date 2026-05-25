"""创建默认租户，用于历史数据"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.config import config
from src.core.models import Tenant

def create_default_tenant():
    """创建默认租户（ID=1）"""
    engine = create_engine(config.db.DATABASE_URL)
    Session = sessionmaker(bind=engine)
    session = Session()

    # 检查是否已存在
    existing = session.query(Tenant).filter(Tenant.id == 1).first()
    if existing:
        print("Default tenant already exists")
        return

    # 创建默认租户
    tenant = Tenant(
        id=1,
        name="Default Tenant",
        slug="default",
        config={"max_products": 100}
    )
    session.add(tenant)
    session.commit()
    print("Default tenant created: ID=1")

if __name__ == "__main__":
    create_default_tenant()