"""数据库会话管理"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator
from src.config import config

engine = create_engine(config.db.DATABASE_URL, pool_size=5, max_overflow=10)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db() -> Generator[Session, None, None]:
    """FastAPI依赖注入用"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()