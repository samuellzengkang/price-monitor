"""告警规则数据仓库（多租户）"""

from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional, List, Dict, Any
from datetime import datetime
from decimal import Decimal

from src.models.alert_rule import AlertRule, AlertLog
from src.models.product import Product


class AlertRepository:
    """告警规则数据操作（租户隔离）"""

    def __init__(self, session: Session):
        self.session = session

    def list_by_tenant(
        self,
        tenant_id: int,
        product_id: Optional[int] = None,
        is_active: bool = True
    ) -> List[Dict[str, Any]]:
        """获取告警规则列表（租户隔离）"""
        sql = """
            SELECT r.id, r.product_fk, r.rule_type, r.threshold, r.compare_mode,
                   r.min_price, r.is_active, r.cooldown_hours, r.last_triggered,
                   p.product_name, p.platform
            FROM alert_rules r
            JOIN products p ON r.product_fk = p.id
            WHERE p.tenant_id = :tenant_id AND r.is_active = :is_active
        """
        params = {"tenant_id": tenant_id, "is_active": is_active}

        if product_id:
            sql += " AND r.product_fk = :product_id"
            params["product_id"] = product_id

        sql += " ORDER BY r.id"

        result = self.session.execute(text(sql), params)
        return [dict(row._mapping) for row in result]

    def get_by_id(self, tenant_id: int, rule_id: int) -> Optional[Dict[str, Any]]:
        """获取单个告警规则（租户隔离）"""
        result = self.session.execute(text("""
            SELECT r.id, r.product_fk, r.rule_type, r.threshold, r.compare_mode,
                   r.min_price, r.is_active, r.cooldown_hours, r.last_triggered,
                   p.product_name, p.platform
            FROM alert_rules r
            JOIN products p ON r.product_fk = p.id
            WHERE r.id = :rule_id AND p.tenant_id = :tenant_id
        """), {"tenant_id": tenant_id, "rule_id": rule_id})
        row = result.fetchone()
        return dict(row._mapping) if row else None

    def create(
        self,
        tenant_id: int,
        product_fk: int,
        rule_type: str,
        threshold: Decimal,
        compare_mode: str = "percentage",
        min_price: Decimal = None,
        cooldown_hours: int = 24
    ) -> AlertRule:
        """创建告警规则"""
        rule = AlertRule(
            tenant_id=tenant_id,
            product_fk=product_fk,
            rule_type=rule_type,
            threshold=threshold,
            compare_mode=compare_mode,
            min_price=min_price,
            is_active=True,
            cooldown_hours=cooldown_hours
        )
        self.session.add(rule)
        self.session.commit()
        return rule

    def update(
        self,
        tenant_id: int,
        rule_id: int,
        threshold: Decimal = None,
        is_active: bool = None,
        cooldown_hours: int = None
    ) -> Optional[AlertRule]:
        """更新告警规则"""
        rule = self.session.query(AlertRule).join(Product).filter(
            AlertRule.id == rule_id,
            Product.tenant_id == tenant_id
        ).first()
        if not rule:
            return None
        if threshold is not None:
            rule.threshold = threshold
        if is_active is not None:
            rule.is_active = is_active
        if cooldown_hours is not None:
            rule.cooldown_hours = cooldown_hours
        self.session.commit()
        return rule

    def delete(self, tenant_id: int, rule_id: int) -> bool:
        """删除告警规则"""
        rule = self.session.query(AlertRule).join(Product).filter(
            AlertRule.id == rule_id,
            Product.tenant_id == tenant_id
        ).first()
        if not rule:
            return False
        self.session.delete(rule)
        self.session.commit()
        return True

    def list_logs_by_tenant(self, tenant_id: int, limit: int = 50) -> List[Dict[str, Any]]:
        """获取告警日志列表（租户隔离）"""
        result = self.session.execute(text("""
            SELECT l.id, l.rule_fk, l.product_fk, l.trigger_time, l.old_price, l.new_price,
                   l.change_pct, l.message, l.push_status, l.push_time,
                   p.product_name, p.platform
            FROM alert_logs l
            JOIN products p ON l.product_fk = p.id
            WHERE p.tenant_id = :tenant_id
            ORDER BY l.trigger_time DESC
            LIMIT :limit
        """), {"tenant_id": tenant_id, "limit": limit})
        return [dict(row._mapping) for row in result]

    def get_rules_by_product(self, tenant_id: int, product_id: int) -> List[Dict[str, Any]]:
        """获取商品的告警规则（租户隔离）"""
        result = self.session.execute(text("""
            SELECT a.id, a.rule_type, a.threshold, a.is_active
            FROM alert_rules a
            JOIN products p ON a.product_fk = p.id
            WHERE p.id = :product_id
                AND p.tenant_id = :tenant_id
                AND a.is_active = true
        """), {"tenant_id": tenant_id, "product_id": product_id})
        return [dict(row._mapping) for row in result]