import pandas as pd


def run_backtest(signals: pd.DataFrame, initial_capital: float = 10000.0, cost_per_trade: float = 0.001) -> pd.DataFrame:
    """Vectorized long/flat backtest with next-day execution.

    Timing convention (no lookahead):
      - signal[t]   is computed from closes up to and including day t
      - the trade is executed at the close of day t+1
      - the new position therefore earns returns from day t+2 onward

    cost_per_trade is charged as a fraction of portfolio value on every
    position change (entry or exit).
    """
    out = signals.copy()
    if isinstance(out.columns, pd.MultiIndex):
        out.columns = out.columns.get_level_values(0)

    # Position held after trading at each day's close (lagged one day from the signal).
    out["position"] = out["signal"].shift(1).fillna(0.0)
    # Exposure during day t's return (close t-1 -> close t) is the position held at close t-1.
    exposure = out["position"].shift(1).fillna(0.0)

    out["asset_return"] = out["Close"].pct_change().fillna(0.0)
    out["trade"] = out["position"].diff().abs().fillna(out["position"].abs())
    out["cost"] = out["trade"] * cost_per_trade

    gross = 1.0 + exposure * out["asset_return"]
    out["strategy_return"] = gross * (1.0 - out["cost"]) - 1.0
    out["total"] = initial_capital * (1.0 + out["strategy_return"]).cumprod()
    return out
