import pandas as pd


def compute_signals(df: pd.DataFrame, short_window: int = 50, long_window: int = 200) -> pd.DataFrame:
    """Long (1) when the short moving average is above the long one, flat (0) otherwise.

    signal[t] uses closes up to and including day t only; the backtest engine
    is responsible for lagging it before trading.
    """
    out = df.copy()
    if isinstance(out.columns, pd.MultiIndex):
        out.columns = out.columns.get_level_values(0)
    out["ma_short"] = out["Close"].rolling(short_window).mean()
    out["ma_long"] = out["Close"].rolling(long_window).mean()
    out = out.dropna(subset=["ma_short", "ma_long"])
    out["signal"] = (out["ma_short"] > out["ma_long"]).astype(int)
    return out
