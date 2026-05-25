"""DDL迁移执行脚本"""

import os
import sys
from pathlib import Path
from sqlalchemy import create_engine, text

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import config

MIGRATIONS_DIR = Path(__file__).parent.parent / "migrations"

def run_migrations():
    """执行所有迁移脚本"""
    engine = create_engine(config.db.DATABASE_URL)

    migration_files = sorted(MIGRATIONS_DIR.glob("*.sql"))

    with engine.connect() as conn:
        for mf in migration_files:
            print(f"Running: {mf.name}")
            sql = mf.read_text()
            # 分割多条SQL（以分号结尾）
            statements = [s.strip() for s in sql.split(";") if s.strip()]
            for stmt in statements:
                if stmt:
                    try:
                        conn.execute(text(stmt))
                    except Exception as e:
                        print(f"  Warning: {e}")
            conn.commit()
            print(f"  Done: {mf.name}")

    print("All migrations completed!")

if __name__ == "__main__":
    run_migrations()