"""RPS：相对价格强度排名（Relative Price Strength）。

定义：在给定窗口 window 内，把每只标的的累计涨幅在全样本中做分位排名（0-100），
作为强度值。只做排名，不判断未来方向。

口径提醒（详见 docs/data-conventions.md）：
- 输入价格必须是前复权收盘价，否则除权会造成虚假跌幅；
- 停牌期间保持前值，不要用 0 或 NaN 代替，否则排名会失真；
- 上市不满 window 个交易日的标的返回 NaN，而不是当作最弱。
"""
from __future__ import annotations

import pandas as pd

__all__ = ["cumulative_return", "rps", "latest_rps", "top_n"]


def cumulative_return(close: pd.DataFrame, window: int) -> pd.DataFrame:
    """窗口内累计收益率。

    close: index 为日期、columns 为标的代码的收盘价矩阵（前复权）。
    """
    if window <= 0:
        raise ValueError("window 必须为正整数")
    return close.pct_change(periods=window, fill_method=None)


def rps(close: pd.DataFrame, window: int = 250, min_periods: int | None = None) -> pd.DataFrame:
    """按窗口内累计涨幅做横向分位排名，返回 0-100 的 RPS 矩阵。

    min_periods: 每行参与排名的有效标的最少数量，默认取标的数的 60%；
                 不足时该日返回 NaN（不打分，而不是给中位分）。
    """
    ret = cumulative_return(close, window)
    if min_periods is None:
        min_periods = max(2, int(close.shape[1] * 0.6))
    valid = ret.notna().sum(axis=1)
    ranked = ret.rank(axis=1, pct=True) * 100
    ranked[valid < min_periods] = float("nan")
    return ranked


def latest_rps(close: pd.DataFrame, window: int = 250) -> pd.Series:
    """最新一个交易日的 RPS 横截面，按降序返回，已剔除 NaN。"""
    series = rps(close, window=window).iloc[-1]
    return series.dropna().sort_values(ascending=False)


def top_n(close: pd.DataFrame, n: int = 10, window: int = 250) -> pd.Series:
    """最新横截面强度前 n 名。"""
    if n <= 0:
        raise ValueError("n 必须为正整数")
    return latest_rps(close, window=window).head(n)
