import numpy as np
import pandas as pd
import pytest

from backtest.engine import run_backtest
from metrics.stats import compute_metrics
from strategy.signals import compute_signals


def make_prices(values):
    idx = pd.bdate_range("2020-01-01", periods=len(values))
    return pd.DataFrame({"Close": np.asarray(values, dtype=float)}, index=idx)


def make_signals(closes, signals):
    df = make_prices(closes)
    df["signal"] = signals
    return df


def random_walk(n=400, seed=0):
    rng = np.random.default_rng(seed)
    return 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))


def test_signal_uses_only_past_prices():
    closes = random_walk()
    base = compute_signals(make_prices(closes), 5, 20)
    shocked = closes.copy()
    shocked[300:] *= 3.0
    after = compute_signals(make_prices(shocked), 5, 20)
    cutoff = base.index[base.index < make_prices(closes).index[300]]
    pd.testing.assert_series_equal(base.loc[cutoff, "signal"], after.loc[cutoff, "signal"])


def test_equity_does_not_depend_on_future_prices():
    closes = random_walk()
    base = run_backtest(compute_signals(make_prices(closes), 5, 20))
    shocked = closes.copy()
    shocked[300:] *= 0.5
    after = run_backtest(compute_signals(make_prices(shocked), 5, 20))
    cutoff = base.index[base.index < make_prices(closes).index[300]]
    pd.testing.assert_series_equal(base.loc[cutoff, "total"], after.loc[cutoff, "total"])


def test_trade_executes_day_after_signal_and_earns_from_following_day():
    # Signal turns on at day 2 -> trade at close of day 3 -> first return earned on day 4.
    closes = [100, 100, 100, 110, 121, 121]
    sig = [0, 0, 1, 1, 1, 1]
    res = run_backtest(make_signals(closes, sig), initial_capital=1000.0, cost_per_trade=0.0)
    assert list(res["position"]) == [0, 0, 0, 1, 1, 1]
    # The jump from 100 -> 110 on day 3 is NOT captured; 110 -> 121 on day 4 is.
    assert res["total"].iloc[3] == pytest.approx(1000.0)
    assert res["total"].iloc[4] == pytest.approx(1100.0)


def test_flat_signal_keeps_capital_unchanged():
    res = run_backtest(make_signals(random_walk(50), [0] * 50), initial_capital=5000.0)
    assert np.allclose(res["total"], 5000.0)


def test_transaction_cost_charged_on_every_position_change():
    closes = [100.0] * 8
    sig = [1, 0, 1, 0, 0, 0, 0, 0]  # executed positions: 0,1,0,1,0,... -> 4 trades
    res = run_backtest(make_signals(closes, sig), initial_capital=1000.0, cost_per_trade=0.01)
    assert int(res["trade"].sum()) == 4
    assert res["total"].iloc[-1] == pytest.approx(1000.0 * 0.99 ** 4)


def test_always_long_tracks_buy_and_hold_minus_entry_cost():
    closes = random_walk(100)
    res = run_backtest(make_signals(closes, [1] * 100), initial_capital=1000.0, cost_per_trade=0.001)
    # Entry at close of day 1, so it tracks the asset from that close onward.
    expected = 1000.0 * 0.999 * closes[-1] / closes[1]
    assert res["total"].iloc[-1] == pytest.approx(expected)


def test_max_drawdown_on_known_path():
    closes = [100, 120, 60, 90, 130]
    res = run_backtest(make_signals(closes, [0] * 5))
    res["total"] = np.array(closes, dtype=float)
    m = compute_metrics(res, initial_capital=100.0)
    assert m["strategy"]["Max Drawdown (%)"] == pytest.approx(-50.0)
    assert m["buy_and_hold"]["Max Drawdown (%)"] == pytest.approx(-50.0)
