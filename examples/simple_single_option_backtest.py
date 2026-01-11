"""
Minimal example: backtest a single option with a simple long-then-short sequence
across a few trading days using the synthetic options dataset.

Steps:
1) Pick one option that stays listed for at least 4 days.
2) Day 1: go long 10 units.
3) Day 2: flatten (sell the 10 units).
4) Day 3: go short 5 units.
5) Day 4: cover the short.

Run from repo root:
    conda run -n mk_opt_local python examples/simple_single_option_backtest.py
"""

from datetime import date
import pandas as pd

from opt_research.backtester import BacktestEngine, BacktestConfig


def find_option_and_window(engine: BacktestEngine, window: int = 4) -> tuple[list[date], str]:
    """Find a window of consecutive days with at least one common option."""
    dates = engine.market_data.get_trading_dates()
    if len(dates) < window:
        raise RuntimeError(f"Need at least {window} trading days in dataset")

    for start in range(0, len(dates) - window + 1):
        block = dates[start:start + window]
        option_sets = [set(engine.market_data.get_options_on_date(d)["option_name"]) for d in block]
        common = set.intersection(*option_sets)
        if not common:
            continue

        # Prefer option expiring after the block to avoid mid-run settlement
        df_day1 = engine.market_data.get_options_on_date(block[0])
        df_common = df_day1[df_day1["option_name"].isin(common)]
        eligible = df_common[df_common["expiration"] > block[-1]]
        option_name = eligible.iloc[0]["option_name"] if not eligible.empty else df_common.iloc[0]["option_name"]
        return block, option_name

    raise RuntimeError("No option found that trades across a full window")


def main() -> None:
    config = BacktestConfig(initial_cash=1_000_000.0)
    engine = BacktestEngine("data/synthetic_options.csv", config)

    (day1, day2, day3, day4), option_name = find_option_and_window(engine, window=4)

    orders = pd.DataFrame(
        [
            {"date": day1, "option_name": option_name, "target_units": 10.0},  # go long
            {"date": day2, "option_name": option_name, "target_units": 0.0},   # flatten
            {"date": day3, "option_name": option_name, "target_units": -5.0},  # go short
            {"date": day4, "option_name": option_name, "target_units": 0.0},   # cover
        ]
    )

    print("Running simple single-option backtest...")
    print(f"Option: {option_name}")
    print(f"Order dates: {day1}, {day2}, {day3}, {day4}")

    simple, comprehensive = engine.run(orders)

    print("\nPortfolio value by date:")
    print(simple.to_string(index=False))

    print("\nPosition snapshots for the tracked option:")
    snap = comprehensive[comprehensive["option_name"] == option_name]
    print(snap[["date", "units", "bid", "ask", "position_value", "unrealized_pnl", "transaction_cost"]].to_string(index=False))

    initial_val = simple.iloc[0]["portfolio_value"]
    final_val = simple.iloc[-1]["portfolio_value"]
    pnl = final_val - initial_val
    pnl_pct = (pnl / initial_val) * 100 if initial_val else 0.0
    print(f"\nP&L: ${pnl:,.2f} ({pnl_pct:+.2f}%) from {day1} to {day4}")


if __name__ == "__main__":
    main()
