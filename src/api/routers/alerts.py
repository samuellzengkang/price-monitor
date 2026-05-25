"""告警规则API"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from sqlalchemy import create_engine, text

from src.config import config

router = APIRouter()
engine = create_engine(config.db.DATABASE_URL)


class AlertRuleCreate(BaseModel):
    """告警规则创建请求"""
    product_fk: int
    rule_type: str  # price_drop / price_raise
    threshold: float
    compare_mode: str = "percentage"  # percentage / absolute
    min_price: Optional[float] = None
    cooldown_hours: int = 24


class AlertRuleUpdate(BaseModel):
    """告警规则更新请求"""
    threshold: Optional[float] = None
    is_active: Optional[bool] = None
    cooldown_hours: Optional[int] = None


@router.get("/", response_model=List[dict])
async def list_alert_rules(
    product_id: Optional[int] = Query(None, description="商品ID筛选"),
    is_active: bool = Query(True, description="是否只返回活跃规则"),
):
    """获取告警规则列表"""
    with engine.connect() as conn:
        sql = """
            SELECT r.id, r.product_fk, r.rule_type, r.threshold, r.compare_mode,
                   r.min_price, r.is_active, r.cooldown_hours, r.last_triggered,
                   p.product_name, p.platform
            FROM alert_rules r
            JOIN products p ON r.product_fk = p.id
            WHERE r.is_active = :is_active
        """
        params = {"is_active": is_active}

        if product_id:
            sql += " AND r.product_fk = :product_id"
            params["product_id"] = product_id

        sql += " ORDER BY r.id"

        result = conn.execute(text(sql), params)
        return [dict(row._mapping) for row in result]


@router.get("/{rule_id}", response_model=dict)
async def get_alert_rule(rule_id: int):
    """获取单个告警规则"""
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT r.id, r.product_fk, r.rule_type, r.threshold, r.compare_mode,
                   r.min_price, r.is_active, r.cooldown_hours, r.last_triggered,
                   p.product_name, p.platform
            FROM alert_rules r
            JOIN products p ON r.product_fk = p.id
            WHERE r.id = :id
        """), {"id": rule_id})
        row = result.fetchone()

        if not row:
            raise HTTPException(status_code=404, detail="规则不存在")

        return dict(row._mapping)


@router.post("/", response_model=dict)
async def create_alert_rule(rule: AlertRuleCreate):
    """创建告警规则"""
    now = datetime.now()

    with engine.connect() as conn:
        result = conn.execute(text("""
            INSERT INTO alert_rules (product_fk, rule_type, threshold, compare_mode,
                                     min_price, is_active, cooldown_hours, created_at, updated_at)
            VALUES (:product_fk, :rule_type, :threshold, :compare_mode,
                   :min_price, true, :cooldown_hours, :now, :now)
            RETURNING id
        """), {
            "product_fk": rule.product_fk,
            "rule_type": rule.rule_type,
            "threshold": rule.threshold,
            "compare_mode": rule.compare_mode,
            "min_price": rule.min_price,
            "cooldown_hours": rule.cooldown_hours,
            "now": now,
        })
        conn.commit()

        return {"id": result.fetchone()[0], "status": "created"}


@router.patch("/{rule_id}", response_model=dict)
async def update_alert_rule(rule_id: int, rule: AlertRuleUpdate):
    """更新告警规则"""
    with engine.connect() as conn:
        result = conn.execute(text("""
            UPDATE alert_rules SET
                threshold = COALESCE(:threshold, threshold),
                is_active = COALESCE(:is_active, is_active),
                cooldown_hours = COALESCE(:cooldown_hours, cooldown_hours),
                updated_at = NOW()
            WHERE id = :id
        """), {
            "id": rule_id,
            "threshold": rule.threshold,
            "is_active": rule.is_active,
            "cooldown_hours": rule.cooldown_hours,
        })
        conn.commit()

        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="规则不存在")

        return {"status": "updated", "id": rule_id}


@router.delete("/{rule_id}")
async def delete_alert_rule(rule_id: int):
    """删除告警规则"""
    with engine.connect() as conn:
        result = conn.execute(text("DELETE FROM alert_rules WHERE id = :id"), {"id": rule_id})
        conn.commit()

        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="规则不存在")

        return {"status": "deleted", "id": rule_id}


@router.get("/logs", response_model=List[dict])
async def list_alert_logs(limit: int = Query(50, ge=1, le=200)):
    """获取告警日志"""
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT l.id, l.rule_fk, l.product_fk, l.trigger_time, l.old_price, l.new_price,
                   l.change_pct, l.message, l.push_status, l.push_time,
                   p.product_name, p.platform
            FROM alert_logs l
            JOIN products p ON l.product_fk = p.id
            ORDER BY l.trigger_time DESC LIMIT :limit
        """), {"limit": limit})
        return [dict(row._mapping) for row in result]