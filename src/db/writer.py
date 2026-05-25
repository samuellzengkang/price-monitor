"""数据库写入层（复用erp-ai UPSERT模式）"""

from typing import Any, Union
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

# PostgreSQL保留字
POSTGRES_RESERVED_WORDS = {
    "group", "order", "select", "where", "from", "having",
    "limit", "offset", "union", "intersect", "except",
    "insert", "update", "delete", "create", "drop",
    "alter", "index", "table", "column", "value", "values", "set",
}


def quote_field_if_reserved(field: str) -> str:
    """对PostgreSQL保留字加引号"""
    if field.lower() in POSTGRES_RESERVED_WORDS:
        return f'"{field}"'
    return field


async def write_main_table(
    table_name: str,
    main_data: list[dict[str, Any]],
    business_key: Union[str, list[str]],
    session: AsyncSession,
) -> int:
    """写入主表（UPSERT幂等性保障）"""
    if not main_data:
        return 0

    # 处理业务主键
    if isinstance(business_key, str):
        business_key = [business_key]

    fields = list(main_data[0].keys())
    quoted_fields = [quote_field_if_reserved(f) for f in fields]

    # 构建SQL
    insert_fields = ", ".join(quoted_fields)
    placeholders = ", ".join([f":{f}" for f in fields])

    conflict_keys = ", ".join([quote_field_if_reserved(k) for k in business_key])
    update_fields = ", ".join([f"{quote_field_if_reserved(f)} = :{f}" for f in fields if f not in business_key])

    sql = f"""
        INSERT INTO {table_name} ({insert_fields})
        VALUES ({placeholders})
        ON CONFLICT ({conflict_keys})
        DO UPDATE SET {update_fields}
    """

    result = await session.execute(text(sql), main_data)
    return result.rowcount


async def write_price_history(
    price_data: list[dict[str, Any]],
    session: AsyncSession,
) -> int:
    """写入价格历史"""
    return await write_main_table("price_history", price_data, ["product_fk", "crawl_time"], session)