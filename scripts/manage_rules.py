"""告警规则管理CLI

功能：
- 添加告警规则（价格下跌/上涨/阈值）
- 查看规则列表
- 启用/禁用规则
- 删除规则
"""

import argparse
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from src.config import config


class AlertRuleManager:
    """告警规则管理器"""

    def __init__(self):
        self.engine = create_engine(config.db.DATABASE_URL)
        self.Session = sessionmaker(bind=self.engine)

    def add_rule(
        self,
        product_fk: int,
        rule_type: str,
        threshold: float,
        compare_mode: str = "percentage",
        min_price: float = None,
        cooldown_hours: int = 24,
    ):
        """添加告警规则"""
        with self.Session() as session:
            session.execute(text("""
                INSERT INTO alert_rules (product_fk, rule_type, threshold, compare_mode,
                                        min_price, is_active, cooldown_hours, created_at, updated_at)
                VALUES (:product_fk, :rule_type, :threshold, :compare_mode,
                       :min_price, true, :cooldown_hours, NOW(), NOW())
            """), {
                "product_fk": product_fk,
                "rule_type": rule_type,
                "threshold": threshold,
                "compare_mode": compare_mode,
                "min_price": min_price,
                "cooldown_hours": cooldown_hours,
            })
            session.commit()

        print(f"✅ 告警规则已添加")
        print(f"   商品ID: {product_fk}")
        print(f"   类型: {rule_type}")
        print(f"   阈值: {threshold}")

    def list_rules(self, product_fk: int = None):
        """列出告警规则"""
        with self.Session() as session:
            if product_fk:
                result = session.execute(text("""
                    SELECT r.id, r.product_fk, p.product_name, r.rule_type, r.threshold,
                           r.compare_mode, r.min_price, r.is_active, r.last_triggered
                    FROM alert_rules r
                    JOIN products p ON r.product_fk = p.id
                    WHERE r.product_fk = :product_fk
                    ORDER BY r.id
                """), {"product_fk": product_fk})
            else:
                result = session.execute(text("""
                    SELECT r.id, r.product_fk, p.product_name, r.rule_type, r.threshold,
                           r.compare_mode, r.min_price, r.is_active, r.last_triggered
                    FROM alert_rules r
                    JOIN products p ON r.product_fk = p.id
                    ORDER BY r.id
                """))

            rules = list(result)

        if not rules:
            print("暂无告警规则")
            return

        print("\n" + "=" * 80)
        print("告警规则列表")
        print("=" * 80)
        print(f"{'ID':<5} {'商品ID':<8} {'商品名称':<30} {'类型':<12} {'阈值':<10} {'状态':<8}")
        print("-" * 80)

        for row in rules:
            rule_id, product_fk, product_name, rule_type, threshold, compare_mode, min_price, is_active, last_triggered = row
            status = "启用" if is_active else "禁用"
            threshold_str = f"{float(threshold)*100:.1f}%" if compare_mode == "percentage" else f"¥{min_price}"
            name_short = (product_name[:28] + "..") if len(product_name or "") > 30 else (product_name or "未知")
            print(f"{rule_id:<5} {product_fk:<8} {name_short:<30} {rule_type:<12} {threshold_str:<10} {status:<8}")

        print("=" * 80)
        print(f"总计: {len(rules)} 条规则")

    def toggle_rule(self, rule_id: int, is_active: bool):
        """启用/禁用规则"""
        with self.Session() as session:
            session.execute(text("""
                UPDATE alert_rules SET is_active = :is_active, updated_at = NOW()
                WHERE id = :rule_id
            """), {"rule_id": rule_id, "is_active": is_active})
            session.commit()

        status = "启用" if is_active else "禁用"
        print(f"✅ 规则 {rule_id} 已{status}")

    def delete_rule(self, rule_id: int):
        """删除规则"""
        with self.Session() as session:
            session.execute(text("DELETE FROM alert_rules WHERE id = :rule_id"), {"rule_id": rule_id})
            session.commit()

        print(f"✅ 规则 {rule_id} 已删除")


def main():
    parser = argparse.ArgumentParser(description="告警规则管理")
    subparsers = parser.add_subparsers(dest="command", help="命令")

    # 添加规则
    add_parser = subparsers.add_parser("add", help="添加告警规则")
    add_parser.add_argument("--product-id", type=int, required=True, help="商品ID")
    add_parser.add_argument("--type", required=True, choices=["price_drop", "price_raise"],
                            help="规则类型: price_drop下跌/price_raise上涨")
    add_parser.add_argument("--threshold", type=float, required=True, help="阈值，如0.05表示5%%")
    add_parser.add_argument("--mode", default="percentage", choices=["percentage", "absolute"],
                            help="比较模式: percentage百分比/absolute绝对值")
    add_parser.add_argument("--min-price", type=float, help="绝对价格阈值，mode=absolute时使用")
    add_parser.add_argument("--cooldown", type=int, default=24, help="冷却时间小时")

    # 列出规则
    list_parser = subparsers.add_parser("list", help="列出告警规则")
    list_parser.add_argument("--product-id", type=int, help="商品ID，可选，不填则列出全部")

    # 启用规则
    enable_parser = subparsers.add_parser("enable", help="启用规则")
    enable_parser.add_argument("--rule-id", type=int, required=True, help="规则ID")

    # 禁用规则
    disable_parser = subparsers.add_parser("disable", help="禁用规则")
    disable_parser.add_argument("--rule-id", type=int, required=True, help="规则ID")

    # 删除规则
    delete_parser = subparsers.add_parser("delete", help="删除规则")
    delete_parser.add_argument("--rule-id", type=int, required=True, help="规则ID")

    args = parser.parse_args()

    manager = AlertRuleManager()

    if args.command == "add":
        manager.add_rule(
            product_fk=args.product_id,
            rule_type=args.type,
            threshold=args.threshold,
            compare_mode=args.mode,
            min_price=args.min_price,
            cooldown_hours=args.cooldown,
        )
    elif args.command == "list":
        manager.list_rules(args.product_id)
    elif args.command == "enable":
        manager.toggle_rule(args.rule_id, True)
    elif args.command == "disable":
        manager.toggle_rule(args.rule_id, False)
    elif args.command == "delete":
        manager.delete_rule(args.rule_id)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()