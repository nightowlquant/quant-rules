"""最小可跑示例：合成数据 -> RPS 排名 -> 价值平均下单计划。

运行：python examples/demo.py
不连接任何行情源，合成数据只用于验证逻辑通路，不是行情，也不能当回测结论。
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from src.rps import top_n  # noqa: E402
from src.value_averaging import plan_order, target_value_path  # noqa: E402


def synthetic_prices(days: int = 500, tickers: int = 30, seed: int = 20261222) -> pd.DataFrame:
    """生成一组可复现的合成价格：30 只标的、几何布朗运动、固定随机种子。"""
    rng = np.random.default_rng(seed)
    drift = rng.normal(0.0002, 0.0004, tickers)
    vol = rng.uniform(0.012, 0.030, tickers)
    shocks = rng.normal(0.0, 1.0, (days, tickers)) * vol + drift
    prices = 10.0 * np.exp(np.cumsum(shocks, axis=0))
    index = pd.bdate_range("2024-01-02", periods=days)
    columns = [f"SYN{i:02d}" for i in range(tickers)]
    return pd.DataFrame(prices, index=index, columns=columns)


def main() -> None:
    close = synthetic_prices()

    picks = top_n(close, n=3, window=60)
    print("== RPS(60) 最新横截面前 3 ==")
    for code, score in picks.items():
        print(f"  {code}  RPS={score:5.1f}")

    path = target_value_path(initial=0.0, step=20000.0, periods=12)
    print("\n== 价值平均 12 期目标市值（万元）==")
    print("  " + "  ".join(f"{v / 10000:.1f}" for v in path))

    code = str(picks.index[0])
    price = close[code]
    shares = 0.0
    print(f"\n== 以 {code} 为例，逐月执行 ==")
    header = f"{'期':>3} {'日期':>12} {'价格':>8} {'目标市值':>10} {'动作':>5} {'股数':>7} {'金额':>10}"
    print(header)
    for i, target in enumerate(path):
        day = price.index[min(len(price) - 1, 120 + i * 21)]
        px = float(price.loc[day])
        plan = plan_order(shares, px, target)
        shares += plan.shares
        print(
            f"{i + 1:>3} {str(day.date()):>12} {px:>8.2f} {target:>10,.0f} "
            f"{plan.action:>5} {plan.shares:>7d} {plan.est_value:>10,.0f}"
        )

    print(f"\n期末持仓 {shares:,.0f} 股，按最后价格市值约 {shares * float(price.iloc[-1]):,.0f} 元")


if __name__ == "__main__":
    main()
