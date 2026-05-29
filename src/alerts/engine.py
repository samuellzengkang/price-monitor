"""价格告警引擎

完整流程：
1. 获取监控商品列表
2. 爬取当前价格
3. 对比历史价格
4. 匹配告警规则
5. 触发推送通知
6. 记录告警日志
"""

import asyncio
import sys
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional
import logging

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.config import config
from src.alerts.notifier import MultiPlatformNotifier, send_price_alert
from src.crawlers.taobao import TaobaoCrawler
from src.crawlers.jd import JDCrawler
from src.crawlers.alibaba import AlibabaCrawler
from src.crawlers.doudian import DoudianCrawler
from src.crawlers.resilience import get_circuit_breaker, RetryWithBackoff

logger = logging.getLogger(__name__)

# 平台爬虫映射
PLATFORM_CRAWLERS = {
    "taobao": TaobaoCrawler,
    "tmall": TaobaoCrawler,
    "jd": JDCrawler,
    "1688": AlibabaCrawler,
    "doudian": DoudianCrawler,
}


@dataclass
class PriceAlert:
    """价格告警"""

    level: str  # info/warning/critical
    message: str
    product_id: int
    product_name: str
    platform: str
    product_url: str
    rule_id: int
    old_price: float
    new_price: float
    change_pct: float


class PriceAlertEngine:
    """价格告警引擎"""

    def __init__(self, cooldown_hours: int = 24):
        self.cooldown_hours = cooldown_hours

    def check_price_change(
        self,
        product: Dict,
        new_price: float,
        rules: List[Dict],
        latest_history: Optional[Dict],
    ) -> List[PriceAlert]:
        """检查价格变化触发告警"""
        alerts = []

        if not latest_history:
            logger.info(f"商品 {product['id']} 无历史价格，跳过告警检查")
            return alerts

        old_price = float(latest_history["price"])
        if old_price <= 0:
            return alerts

        change_pct = (new_price - old_price) / old_price

        for rule in rules:
            if not rule["is_active"]:
                continue

            # 冷却时间检查
            if rule["last_triggered"]:
                cooldown_end = rule["last_triggered"] + timedelta(hours=self.cooldown_hours)
                if datetime.now() < cooldown_end:
                    logger.debug(f"规则 {rule['id']} 在冷却期内，跳过")
                    continue

            triggered = False
            message = ""
            level = "info"

            # 价格下跌告警
            if rule["rule_type"] == "price_drop":
                if rule["compare_mode"] == "percentage":
                    if change_pct <= -float(rule["threshold"]):
                        triggered = True
                        message = f"价格下跌{abs(change_pct) * 100:.1f}%，从¥{old_price:.2f}降至¥{new_price:.2f}"
                        level = "warning" if abs(change_pct) < 0.2 else "critical"
                elif rule["compare_mode"] == "absolute":
                    if new_price <= float(rule["min_price"]):
                        triggered = True
                        message = f"价格跌破阈值¥{rule['min_price']:.2f}, 当前¥{new_price:.2f}"
                        level = "critical"

            # 价格上涨告警
            elif rule["rule_type"] == "price_raise":
                if rule["compare_mode"] == "percentage":
                    if change_pct >= float(rule["threshold"]):
                        triggered = True
                        message = f"价格上涨{change_pct * 100:.1f}%，从¥{old_price:.2f}升至¥{new_price:.2f}"
                        level = "info"

            if triggered:
                alerts.append(
                    PriceAlert(
                        level=level,
                        message=message,
                        product_id=product["id"],
                        product_name=product["product_name"] or "未知商品",
                        platform=product["platform"],
                        product_url=product["product_url"],
                        rule_id=rule["id"],
                        old_price=old_price,
                        new_price=new_price,
                        change_pct=change_pct,
                    )
                )

        return alerts


class PriceMonitorEngine:
    """完整价格监控引擎"""

    def __init__(self):
        self.db_url = config.db.DATABASE_URL
        self.engine = create_engine(self.db_url)
        self.Session = sessionmaker(bind=self.engine)
        self.notifier = MultiPlatformNotifier()
        self.browser_data_dir = Path(config.crawler.BROWSER_DATA_DIR)
        self.headless = config.crawler.CRAWL_HEADLESS

    def create_crawl_job(
        self,
        tenant_id: int,
        job_type: str = "scheduled",
        trigger_source: str = "scheduler"
    ) -> int:
        """创建爬取任务记录"""
        with self.Session() as session:
            result = session.execute(text("""
                INSERT INTO crawl_jobs (tenant_id, job_type, status, started_at, trigger_source)
                VALUES (:tenant_id, :job_type, 'running', NOW(), :trigger_source)
                RETURNING id
            """), {"tenant_id": tenant_id, "job_type": job_type, "trigger_source": trigger_source})
            session.commit()
            return result.fetchone()[0]

    def update_crawl_job(
        self,
        job_id: int,
        status: str,
        products_total: int,
        products_success: int,
        products_failed: int,
        alerts_triggered: int = 0,
        error_msg: str = None
    ):
        """更新爬取任务记录"""
        with self.Session() as session:
            session.execute(text("""
                UPDATE crawl_jobs SET
                    status = :status,
                    finished_at = NOW(),
                    products_total = :products_total,
                    products_success = :products_success,
                    products_failed = :products_failed,
                    alerts_triggered = :alerts_triggered,
                    error_msg = :error_msg
                WHERE id = :job_id
            """), {
                "job_id": job_id,
                "status": status,
                "products_total": products_total,
                "products_success": products_success,
                "products_failed": products_failed,
                "alerts_triggered": alerts_triggered,
                "error_msg": error_msg,
            })
            session.commit()

    def get_active_products(self, tenant_id: Optional[int] = None) -> List[Dict]:
        """获取活跃监控商品（可选租户隔离）"""
        with self.Session() as session:
            sql = """
                SELECT p.id, p.platform, p.product_id, p.product_url, p.product_name,
                       p.target_price, p.sku_id, p.tenant_id
                FROM products p
                WHERE p.is_active = true
            """
            params = {}

            if tenant_id:
                sql += " AND p.tenant_id = :tenant_id"
                params["tenant_id"] = tenant_id

            result = session.execute(text(sql), params)
            return [dict(row._mapping) for row in result]

    def get_alert_rules(self, product_fk: int) -> List[Dict]:
        """获取商品的告警规则"""
        with self.Session() as session:
            result = session.execute(text("""
                SELECT id, rule_type, threshold, compare_mode, min_price,
                       is_active, cooldown_hours, last_triggered
                FROM alert_rules
                WHERE product_fk = :product_fk AND is_active = true
            """), {"product_fk": product_fk})
            return [dict(row._mapping) for row in result]

    def get_latest_price(self, product_fk: int) -> Optional[Dict]:
        """获取商品最新价格历史"""
        with self.Session() as session:
            result = session.execute(text("""
                SELECT id, price, crawl_time, crawl_status
                FROM price_history
                WHERE product_fk = :product_fk AND crawl_status = 'success'
                ORDER BY crawl_time DESC LIMIT 1
            """), {"product_fk": product_fk})
            row = result.fetchone()
            return dict(row._mapping) if row else None

    def save_price_history(self, product_fk: int, price: float, crawl_status: str, error_msg: str = None):
        """保存价格历史"""
        with self.Session() as session:
            session.execute(text("""
                INSERT INTO price_history (product_fk, crawl_time, price, crawl_status, error_msg)
                VALUES (:product_fk, NOW(), :price, :crawl_status, :error_msg)
                ON CONFLICT (product_fk, crawl_time) DO NOTHING
            """), {
                "product_fk": product_fk,
                "price": price,
                "crawl_status": crawl_status,
                "error_msg": error_msg,
            })
            session.commit()

    def save_alert_log(self, alert: PriceAlert, push_results: List[Dict]):
        """保存告警日志"""
        push_status = "success" if any(r.get("is_pushed") for r in push_results) else "failed"
        push_time = datetime.now() if push_status == "success" else None

        with self.Session() as session:
            session.execute(text("""
                INSERT INTO alert_logs (rule_fk, product_fk, trigger_time, old_price, new_price,
                                       change_pct, message, push_status, push_time)
                VALUES (:rule_fk, :product_fk, NOW(), :old_price, :new_price,
                       :change_pct, :message, :push_status, :push_time)
            """), {
                "rule_fk": alert.rule_id,
                "product_fk": alert.product_id,
                "old_price": alert.old_price,
                "new_price": alert.new_price,
                "change_pct": alert.change_pct,
                "message": alert.message,
                "push_status": push_status,
                "push_time": push_time,
            })
            session.commit()

        # 更新规则的last_triggered
        with self.Session() as session:
            session.execute(text("""
                UPDATE alert_rules SET last_triggered = NOW() WHERE id = :rule_id
            """), {"rule_id": alert.rule_id})
            session.commit()

    async def crawl_product_price(self, product: Dict) -> Optional[float]:
        """爬取单个商品价格（集成熔断器+重试）"""
        platform = product["platform"]
        if platform not in PLATFORM_CRAWLERS:
            logger.warning(f"不支持的平台: {platform}")
            return None

        # 检查熔断器
        circuit_breaker = get_circuit_breaker(platform)
        if not circuit_breaker.is_available():
            logger.warning(f"[熔断] {platform} 熔断器打开，跳过爬取")
            self.save_price_history(product["id"], 0, "skipped", f"平台{platform}熔断中")
            return None

        crawler_class = PLATFORM_CRAWLERS[platform]
        crawler = crawler_class(self.browser_data_dir, headless=self.headless)

        retry_handler = RetryWithBackoff(max_retries=3, base_delay=2.0)

        async def do_crawl():
            """单次爬取操作"""
            await crawler.init_browser()
            result = await crawler.crawl_price(product["product_url"], product.get("sku_id"))
            await crawler.close()
            return result

        try:
            result = await retry_handler.execute(do_crawl)

            if result["crawl_status"] == "success":
                circuit_breaker.record_success()
                return result["price"]
            else:
                circuit_breaker.record_failure()
                logger.error(f"爬取失败: {result['error_msg']}")
                self.save_price_history(product["id"], 0, "failed", result["error_msg"])
                return None

        except Exception as e:
            circuit_breaker.record_failure()
            logger.error(f"爬虫异常: {e}")
            try:
                await crawler.close()
            except:
                pass
            return None

    async def monitor_all_products(self, tenant_id: Optional[int] = None, trigger_source: str = "scheduler") -> Dict:
        """监控所有商品（可选租户隔离）"""
        products = self.get_active_products(tenant_id)
        logger.info(f"开始监控 {len(products)} 个商品" + (f" [tenant={tenant_id}]" if tenant_id else ""))

        # 创建爬取任务记录
        job_id = None
        if tenant_id:
            job_id = self.create_crawl_job(tenant_id, job_type="scheduled", trigger_source=trigger_source)

        results = {
            "total": len(products),
            "success": 0,
            "failed": 0,
            "alerts": 0,
            "alert_details": [],
            "job_id": job_id,
        }

        alert_engine = PriceAlertEngine(cooldown_hours=config.alert.ALERT_COOLDOWN_HOURS)

        for product in products:
            logger.info(f"监控商品: {product['product_name'][:30]}...")

            # 爬取当前价格
            new_price = await self.crawl_product_price(product)

            if new_price is None:
                results["failed"] += 1
                continue

            results["success"] += 1

            # 保存价格历史
            self.save_price_history(product["id"], new_price, "success")

            # 获取最新历史价格（用于对比）
            latest_history = self.get_latest_price(product["id"])

            # 获取告警规则
            rules = self.get_alert_rules(product["id"])

            if rules:
                # 检查是否触发告警
                alerts = alert_engine.check_price_change(product, new_price, rules, latest_history)

                for alert in alerts:
                    results["alerts"] += 1
                    results["alert_details"].append(asdict(alert))

                    logger.warning(f"触发告警: {alert.message}")

                    # 发送推送通知
                    push_results = self.notifier.send_alert(asdict(alert))

                    # 记录告警日志
                    self.save_alert_log(alert, push_results)

        # 更新爬取任务记录
        if job_id:
            status = "success" if results["failed"] == 0 else ("partial" if results["success"] > 0 else "failed")
            self.update_crawl_job(
                job_id=job_id,
                status=status,
                products_total=results["total"],
                products_success=results["success"],
                products_failed=results["failed"],
                alerts_triggered=results["alerts"]
            )

        logger.info(f"监控完成: 成功{results['success']}, 失败{results['failed']}, 告警{results['alerts']}")
        return results


async def run_monitor(tenant_id: Optional[int] = None):
    """运行监控任务（可选租户隔离）"""
    engine = PriceMonitorEngine()
    return await engine.monitor_all_products(tenant_id)