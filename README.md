# Moving-Average Crossover Backtester

A vectorized backtesting engine for a dual moving-average crossover strategy, built with no lookahead bias, transaction costs on every trade, and honest benchmarking against buy-and-hold.

## Project Structure
```
ma-crossover-backtester/
├── data/           # Price download (yfinance, split/dividend-adjusted closes)
├── strategy/       # 50/200-day moving-average signal generation
├── backtest/       # Vectorized long/flat P&L engine with next-day execution
├── metrics/        # Return, Sharpe ratio and drawdown statistics
├── viz/            # Equity curve and drawdown charts
└── tests/          # Unit tests (lookahead, timing, costs, metrics)
```

## Quickstart
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
pytest
```

## Methodology Notes
- **No lookahead bias**: the signal for day t uses closes up to and including day t. The trade is executed at the close of day t+1, so a new position only earns returns from day t+2 onward. Unit tests check both the timing and that changing future prices never changes past equity.
- **Vectorized engine**: positions, returns and costs are computed as whole-column pandas operations, with no per-day loop.
- **Transaction costs**: 0.1% of portfolio value is charged on every position change (entry and exit).
- **Benchmark**: buy-and-hold of the same asset over the same window.
- **Sharpe ratio**: annualized from daily returns in excess of a 4% risk-free rate.

## Results
Data: SPY, 2015-01-01 to 2024-01-01 | Starting capital: $10,000.
The first 200 trading days are used to warm up the long moving average, so performance is measured from 2015-10-16 for both the strategy and buy-and-hold.

| Metric                | MA Crossover | Buy & Hold |
|-----------------------|--------------|------------|
| Total Return (%)      | 86.24        | 170.84     |
| Annualized Return (%) | 7.88         | 12.93      |
| Sharpe Ratio          | 0.315        | 0.538      |
| Max Drawdown (%)      | -33.72       | -33.72     |
| Trades                | 9            | 1          |

The strategy moved to cash in March 2022 and stayed out until January 2023, avoiding most of the 2022 rate-hike drawdown. It did not avoid the March 2020 COVID crash: the 200-day average was too slow to react, the strategy only exited on 2020-04-01 (after the bottom), and so its maximum drawdown is the same as buy-and-hold's. Over the full period, buy-and-hold outperformed on both absolute and risk-adjusted terms.

## Limitations
- **Slow signals**: the 200-day MA reacts too slowly to sudden market dislocations such as the COVID crash. The strategy is better suited to slow-moving bear markets.
- **Whipsaw and opportunity cost**: exits in early 2016, December 2018 and April 2020 were followed by fast recoveries, so the strategy sat in cash for much of each rebound.
- **Single asset**: tested only on SPY. Results may differ on other assets.
- **No parameter optimization**: the 50/200 windows were chosen by convention. Tuning them on this same data would overfit and overstate performance.
- **Close-only execution**: trades are assumed to fill at the closing price with a flat cost; slippage and bid-ask spreads are not modeled separately.

## What I'd Do Differently
Starting over, I'd change three things. 

- First, I'd stop treating a single backtest on a single asset as meaningful evidence — one clean-looking result on SPY proves almost nothing, so I'd test across multiple assets and distinct market regimes (e.g. a sideways decade like the 2000s, not just the 2015–2024 bull market) to see whether the strategy holds up or whether I just got a flattering window.
-  Second, I'd build out-of-sample / walk-forward validation from the start rather than reporting in-sample numbers, since the real question isn't "did this work on history" but "would it have worked on data I hadn't seen."
-  Third, I'd separate the signal logic from the cost and execution assumptions more cleanly, so I could stress-test slippage and transaction-cost sensitivity independently instead of baking one fixed assumption into the engine.
-  More broadly, the project taught me to be suspicious of my own results. The most useful output here wasn't the strategy — it was confirming that a conventional, un-optimized MA crossover underperforms, which is a more honest finding than a tuned strategy that looks good only because it was fit to the same data I tested it on.
