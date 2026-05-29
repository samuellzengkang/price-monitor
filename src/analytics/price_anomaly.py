"""价格异动检测引擎

异动类型:
- critical: 单日跌幅 > 15%
- warning: 7日均价偏离 > 2σ
- info: 竞品低于我方SKU（需ERP SKU映射）

统计方法:
- 使用历史价格计算均值和标准差
- 7日滑动窗口检测异常波动
"""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from typing import List, Dict, Optional, Tuple
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

logger = logging.getLogger(__name__)


@dataclass
class PriceAnomaly:
    """价格异动"""
    anomaly_type: str  # critical/warning/info
    product_id: int
    product_name: str
    platform: str
    current_price: Decimal
    reference_price: Decimal
    change_pct: float
    message: str
    detected_at: datetime
    std_dev: Optional[float] = None  # 标准差偏离值（可选）


class PriceAnomalyDetector:
    """价格异动检测器"""

    def __init__(self, db_url: str):
        self.db_url = db_url
        self.engine = create_engine(db_url)
        self.Session = sessionmaker(bind=self.engine)

    def get_price_history(
        self,
        product_id: int,
        days: int = 30
    ) -> List[Tuple[datetime, Decimal]]:
        """获取商品价格历史"""
        with self.Session() as session:
            result = session.execute(text("""
                SELECT crawl_time, price
                FROM price_history
                WHERE product_fk = :product_id
                    AND crawl_status = 'success'
                    AND crawl_time >= NOW() - INTERVAL '%s days'
                ORDER BY crawl_time ASC
            """) % days, {"product_id": product_id})
            return [(row[0], Decimal(str(row[1]))) for row in result]

    def calculate_stats(self, prices: List[Decimal]) -> Tuple[Decimal, Decimal]:
        """计算均值和标准差"""
        if not prices:
            return Decimal(0), Decimal(0)

        n = len(prices)
        mean = sum(prices) / n

        if n < 2:
            return mean, Decimal(0)

        variance = sum((p - mean) ** 2 for p in prices) / (n - 1)
        std_dev = variance.sqrt() if variance > 0 else Decimal(0)

        return mean, std_dev

    def detect_daily_drop(
        self,
        current_price: Decimal,
        previous_price: Decimal,
        threshold: float = 0.15
    ) -> Optional[PriceAnomaly]:
        """检测单日跌幅异动"""
        if previous_price <= 0:
            return None

        change_pct = float((current_price - previous_price) / previous_price)

        if change_pct <= -threshold:
            return PriceAnomaly(
                anomaly_type="critical",
                product_id=0,  # 需调用方填充
                product_name="",  # 需调用方填充
                platform="",  # 需调用方填充
                current_price=current_price,
                reference_price=previous_price,
                change_pct=change_pct,
                message=f"单日跌幅{abs(change_pct)*100:.1f}%，超过阈值{threshold*100:.0f}%"
            )

        return None

    def detect_std_deviation(
        self,
        current_price: Decimal,
        mean: Decimal,
        std_dev: Decimal,
        threshold: float = 2.0
    ) -> Optional[PriceAnomaly]:
        """检测标准差偏离异动"""
        if std_dev <= 0 or mean <= 0:
            return None

        deviation = float(abs(current_price - mean) / std_dev)

        if deviation >= threshold:
            direction = "低于" if current_price < mean else "高于"
            return PriceAnomaly(
                anomaly_type="warning",
                product_id=0,
                product_name="",
                platform="",
                current_price=current_price,
                reference_price=mean,
                change_pct=float((current_price - mean) / mean),
                std_dev=deviation,
                message=f"当前价格{direction}7日均价{deviation:.1f}σ"
            )

        return None

    def detect_for_product(
        self,
        product_id: int,
        product_name: str,
        platform: str,
        current_price: Decimal,
        history_days: int = 7
    ) -> List[PriceAnomaly]:
        """检测单个商品的价格异动"""
        anomalies = []

        # 获取历史价格
        history = self.get_price_history(product_id, days=history_days + 1)
        if len(history) < 2:
            logger.debug(f"商品{product_id}历史数据不足，跳过异动检测")
            return anomalies

        prices = [p for _, p in history]
        previous_price = prices[-2] if len(prices) >= 2 else prices[-1]

        # 1. 检测单日跌幅
        daily_drop = self.detect_daily_drop(current_price, previous_price)
        if daily_drop:
            daily_drop.product_id = product_id
            daily_drop.product_name = product_name
            daily_drop.platform = platform
            daily_drop.detected_at = datetime.now()
            anomalies.append(daily_drop)
            logger.warning(f"[异动检测] 商品{product_name}: {daily_drop.message}")

        # 2. 检测标准差偏离（使用最近7天）
        recent_prices = prices[-7:] if len(prices) >= 7 else prices
        mean, std_dev = self.calculate_stats(recent_prices)

        std_anomaly = self.detect_std_deviation(current_price, mean, std_dev)
        if std_anomaly:
            std_anomaly.product_id = product_id
            std_anomaly.product_name = product_name
            std_anomaly.platform = platform
            std_anomaly.detected_at = datetime.now()
            anomalies.append(std_anomaly)
            logger.info(f"[异动检测] 商品{product_name}: {std_anomaly.message}")

        return anomalies

    def detect_for_tenant(
        self,
        tenant_id: int,
        product_ids: Optional[List[int]] = None
    ) -> List[PriceAnomaly]:
        """检测租户所有商品的价格异动"""
        anomalies = []

        with self.Session() as session:
            # 获取租户商品最新价格
            if product_ids:
                products_result = session.execute(text("""
                    SELECT p.id, p.product_name, p.platform, h.price
                    FROM products p
                    JOIN price_history h ON p.id = h.product_fk
                    WHERE p.tenant_id = :tenant_id
                        AND p.id IN :product_ids
                        AND h.crawl_status = 'success'
                        AND h.crawl_time >= NOW() - INTERVAL '1 day'
                    ORDER BY h.crawl_time DESC
                """), {"tenant_id": tenant_id, "product_ids": tuple(product_ids)})
            else:
                products_result = session.execute(text("""
                    SELECT DISTINCT ON (p.id)
                        p.id, p.product_name, p.platform, h.price
                    FROM products p
                    JOIN price_history h ON p.id = h.product_fk
                    WHERE p.tenant_id = :tenant_id
                        AND p.is_active = true
                        AND h.crawl_status = 'success'
                    ORDER BY p.id, h.crawl_time DESC
                """), {"tenant_id": tenant_id})

            for row in products_result:
                product_id, product_name, platform, price = row
                product_anomalies = self.detect_for_product(
                    product_id, product_name, platform, Decimal(str(price))
                )
                anomalies.extend(product_anomalies)

        logger.info(f"[异动检测] 租户{tenant_id}检测完成，发现{len(anomalies)}个异动")
        return anomalies