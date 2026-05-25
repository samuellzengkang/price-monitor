"""初始化数据库"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from src.config import get_db_config
from src.models import Base


async def init_db():
    """创建所有表"""
    db_config = get_db_config()
    engine = create_async_engine(db_config.async_url, echo=True)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    await engine.dispose()
    print("✅ 数据库表创建完成")


if __name__ == "__main__":
    asyncio.run(init_db())