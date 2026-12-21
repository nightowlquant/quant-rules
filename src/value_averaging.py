"""价值平均（Value Averaging）仓位规则。

思路：给账户设一条「目标市值路径」，每期让实际市值回到路径上，
差额用当期价格换算成股数买入或卖出。规则定仓位，情绪不参与。

口径：
- 以「股」为单位，A 股默认 100 股一手，不足一手的差额不动；
- 最小成交额低于阈值视为噪音，不交易；
- 卖出不允许超过当前持仓，且同样按整手向下取整。
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["OrderPlan", "target_value_path", "plan_order"]


@dataclass(frozen=True)
class OrderPlan:
    action: str           # buy / sell / hold
    shares: int           # 正数为买入，负数为卖出
    est_value: float      # 预估成交金额（按给定价格）
    target_value: float   # 本期目标市值
    current_value: float  # 本期实际市值
    note: str


def target_value_path(initial: float, step: float, periods: int, grow: float = 0.0) -> list[float]:
    """生成累进目标市值路径。

    initial: 起始目标市值
    step:    每期新增投入（固定额）
    periods: 期数
    grow:    每期 step 的递增率（0.02 表示每期多投 2%），0 即完全固定
    """
    if periods <= 0:
        raise ValueError("periods 必须为正整数")
    if initial < 0 or step < 0:
        raise ValueError("initial / step 不能为负")
    path: list[float] = []
    current = initial
    amount = step
    for _ in range(periods):
        current += amount
        path.append(round(current, 2))
        amount *= 1.0 + grow
    return path


def plan_order(
    current_shares: float,
    price: float,
    target_value: float,
    *,
    lot: int = 100,
    min_trade_value: float = 100.0,
) -> OrderPlan:
    """按目标市值给出本期下单计划。"""
    if price <= 0:
        raise ValueError("price 必须为正")
    if lot <= 0:
        raise ValueError("lot 必须为正")

    current_value = current_shares * price
    gap = target_value - current_value

    if abs(gap) < min_trade_value:
        return OrderPlan("hold", 0, 0.0, target_value, current_value, "差额低于最小成交额，不动")

    whole_shares = int(abs(gap) // price)
    lots = whole_shares // lot
    if lots == 0:
        return OrderPlan("hold", 0, 0.0, target_value, current_value, "不足一手，不动")

    shares = lots * lot
    if gap > 0:
        return OrderPlan(
            "buy", shares, shares * price, target_value, current_value, f"补足 {gap:,.0f} 元缺口"
        )

    sellable = int(current_shares // lot) * lot
    shares = min(shares, sellable)
    if shares == 0:
        return OrderPlan("hold", 0, 0.0, target_value, current_value, "持仓不足一手，无法卖出")
    return OrderPlan(
        "sell", -shares, shares * price, target_value, current_value, f"超出目标 {-gap:,.0f} 元"
    )
