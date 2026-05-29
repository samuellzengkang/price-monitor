"""AI定价建议模块

可选功能：依赖LLM API（OpenAI/Claude）
输入：30天价格序列 + 类目 + 目标毛利率
输出：建议价位区间 + 理由

无API Key时优雅降级：返回规则引擎结果
"""

import logging
from dataclasses import dataclass
from decimal import Decimal
from typing import List, Optional, Dict
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class PricingAdvice:
    """定价建议"""
    product_id: int
    product_name: str
    current_price: Decimal
    suggested_min: Decimal
    suggested_max: Decimal
    suggested_optimal: Decimal
    reasoning: str
    confidence: str  # high/medium/low
    source: str  # ai/rule


class PricingAdvisor:
    """定价建议器"""

    def __init__(self, llm_api_key: Optional[str] = None):
        self.llm_api_key = llm_api_key
        self.has_llm = llm_api_key is not None

    def analyze_price_history(
        self,
        prices: List[Decimal],
        target_margin: Optional[float] = None,
        cost_price: Optional[Decimal] = None,
    ) -> Dict:
        """分析价格历史，生成基础建议"""
        if not prices:
            return {"min": 0, "max": 0, "optimal": 0, "reasoning": "无历史数据"}

        n = len(prices)
        mean = sum(prices) / n
        min_price = min(prices)
        max_price = max(prices)

        # 计算趋势（最近7天vs之前）
        recent = prices[-7:] if n >= 7 else prices
        earlier = prices[:-7] if n >= 14 else prices

        trend = "stable"
        if len(earlier) > 0 and len(recent) > 0:
            recent_avg = sum(recent) / len(recent)
            earlier_avg = sum(earlier) / len(earlier)
            change = (recent_avg - earlier_avg) / earlier_avg
            if change > 0.05:
                trend = "rising"
            elif change < -0.05:
                trend = "falling"

        # 基础建议
        suggested_min = min_price * Decimal("1.02")  # 略高于最低价
        suggested_max = max_price * Decimal("0.98")  # 略低于最高价
        suggested_optimal = mean

        reasoning = f"基于{n}天历史数据分析：均值¥{mean:.2f}, 最低¥{min_price:.2f}, 最高¥{max_price:.2f}, 趋势{trend}"

        # 考虑毛利率目标
        if target_margin and cost_price:
            target_price = cost_price * Decimal(str(1 + target_margin))
            if target_price > suggested_min and target_price < suggested_max:
                suggested_optimal = target_price
                reasoning += f", 目标毛利率{target_margin*100:.0f}%对应¥{target_price:.2f}"

        return {
            "min": float(suggested_min),
            "max": float(suggested_max),
            "optimal": float(suggested_optimal),
            "reasoning": reasoning,
            "trend": trend,
        }

    def get_ai_advice(
        self,
        product_name: str,
        platform: str,
        price_history: List[Dict],
        category: Optional[str] = None,
        target_margin: Optional[float] = None,
    ) -> PricingAdvice:
        """获取AI定价建议（降级到规则引擎）"""
        prices = [Decimal(str(p["price"])) for p in price_history]

        analysis = self.analyze_price_history(prices, target_margin)

        if self.has_llm:
            # TODO: 调用LLM API生成更智能的建议
            # 当前降级到规则引擎
            logger.info("[定价建议] 有LLM Key但未实现，降级到规则引擎")
            source = "rule"
        else:
            logger.info("[定价建议] 无LLM Key，使用规则引擎")
            source = "rule"

        return PricingAdvice(
            product_id=0,
            product_name=product_name,
            current_price=prices[-1] if prices else Decimal(0),
            suggested_min=Decimal(str(analysis["min"])),
            suggested_max=Decimal(str(analysis["max"])),
            suggested_optimal=Decimal(str(analysis["optimal"])),
            reasoning=analysis["reasoning"],
            confidence="medium",
            source=source,
        )


# 单例
_pricing_advisor: Optional[PricingAdvisor] = None


def get_pricingadvisor(api_key: Optional[str] = None) -> PricingAdvisor:
    """获取定价建议器"""
    if _pricing_advisor is None:
        _pricing_advisor = PricingAdvisor(api_key)
    return _pricing_advisor