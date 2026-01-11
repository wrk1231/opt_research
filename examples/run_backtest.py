"""
Example backtest run using synthetic option data.

This script demonstrates how to use the BacktestEngine to run a simple
backtest with sample trading orders.
"""

import pandas as pd
from datetime import date
from opt_research.backtester import BacktestEngine, BacktestConfig


def main():
    """Run example backtest."""
    
    print("=" * 70)
    print(" Option Backtest Example")
    print("=" * 70)
    
    # Configuration
    config = BacktestConfig(
        initial_cash=10_000_000.0,
        allow_negative_value=True,
        allow_borrowing=True
    )
    
    print(f"\nBacktest Configuration:")
    print(f"  Initial Cash: ${config.initial_cash:,.2f}")
    print(f"  Allow Negative Value: {config.allow_negative_value}")
    print(f"  Allow Borrowing: {config.allow_borrowing}")
    
    # Create backtest engine
    csv_path = "data/synthetic_options.csv"
    print(f"\nLoading market data from: {csv_path}")
    
    engine = BacktestEngine(csv_path, config)
    
    print(f"  Trading days: {len(engine.market_data.dates)}")
    print(f"  Date range: {engine.market_data.dates[0]} to {engine.market_data.dates[-1]}")
    print(f"  Total options: {len(engine.market_data.data)}")
    
    # Create sample orders
    # Strategy: Buy near-ATM calls, hold for a few days, then sell
    dates = engine.market_data.dates
    
    # Day 1: Buy 2 options
    day1 = dates[0]
    options_day1 = engine.market_data.get_options_on_date(day1)
    
    # Find near-ATM calls expiring in at least 10 days to avoid early expiration
    min_expiration = day1 + pd.Timedelta(days=10)
    atm_calls = options_day1[
        (options_day1['option_type'] == 'call') &
        (options_day1['moneyness'] >= 0.98) &
        (options_day1['moneyness'] <= 1.02) &
        (options_day1['expiration'] >= min_expiration)
    ].head(2)
    
    if len(atm_calls) < 2:
        print("\n⚠️  Not enough ATM calls found for example")
        return
    
    option1 = atm_calls.iloc[0]['option_name']
    option2 = atm_calls.iloc[1]['option_name']
    
    print(f"\nSample Trading Strategy:")
    print(f"  Day 1 ({day1}): Buy 10 units of {option1}")
    print(f"  Day 1 ({day1}): Buy 5 units of {option2}")
    
    orders = [
        {'date': day1, 'option_name': option1, 'target_units': 10.0},
        {'date': day1, 'option_name': option2, 'target_units': 5.0},
    ]
    
    # Check if options are available on later dates before adding more orders
    if len(dates) >= 3:
        day3 = dates[2]
        options_day3 = engine.market_data.get_options_on_date(day3)
        if option1 in options_day3['option_name'].values:
            orders.append({'date': day3, 'option_name': option1, 'target_units': 15.0})
            print(f"  Day 3 ({day3}): Increase {option1} to 15 units (buy 5 more)")
        else:
            print(f"  Day 3 ({day3}): {option1} has expired or not available")
    
    # Day 5: Close position 2
    if len(dates) >= 5:
        day5 = dates[4]
        options_day5 = engine.market_data.get_options_on_date(day5)
        if option2 in options_day5['option_name'].values:
            orders.append({'date': day5, 'option_name': option2, 'target_units': 0.0})
            print(f"  Day 5 ({day5}): Close {option2} position (sell all)")
        else:
            print(f"  Day 5 ({day5}): {option2} has expired or not available")
    
    # Day 7: Close position 1
    if len(dates) >= 7:
        day7 = dates[6]
        options_day7 = engine.market_data.get_options_on_date(day7)
        if option1 in options_day7['option_name'].values:
            orders.append({'date': day7, 'option_name': option1, 'target_units': 0.0})
            print(f"  Day 7 ({day7}): Close {option1} position (sell all)")
        else:
            print(f"  Day 7 ({day7}): {option1} has expired or not available")
    
    # Create orders DataFrame
    orders_df = pd.DataFrame(orders)
    
    # Run backtest
    print("\n" + "=" * 70)
    print(" Running Backtest...")
    print("=" * 70)
    
    simple_output, comprehensive_output = engine.run(orders_df)
    
    # Display results
    print("\n" + "=" * 70)
    print(" Simple Output (Portfolio Value Over Time)")
    print("=" * 70)
    print(simple_output.to_string(index=False))
    
    print("\n" + "=" * 70)
    print(" Performance Summary")
    print("=" * 70)
    
    initial_value = simple_output.iloc[0]['portfolio_value']
    final_value = simple_output.iloc[-1]['portfolio_value']
    pnl = final_value - initial_value
    pnl_pct = (pnl / initial_value) * 100
    
    print(f"  Initial Portfolio Value: ${initial_value:,.2f}")
    print(f"  Final Portfolio Value:   ${final_value:,.2f}")
    print(f"  Total P&L:              ${pnl:,.2f} ({pnl_pct:+.4f}%)")
    
    # Show some comprehensive output
    print("\n" + "=" * 70)
    print(" Position Details (First Day with Positions)")
    print("=" * 70)
    
    first_position_date = comprehensive_output.iloc[0]['date']
    first_day_positions = comprehensive_output[
        comprehensive_output['date'] == first_position_date
    ]
    
    display_cols = [
        'option_name', 'option_type', 'units', 'bid', 'ask',
        'position_value', 'unrealized_pnl', 'transaction_cost'
    ]
    print(first_day_positions[display_cols].to_string(index=False))
    
    # Show transaction history
    print("\n" + "=" * 70)
    print(" Transaction History")
    print("=" * 70)
    
    trade_history_df = engine.portfolio.get_trade_history_df()
    if len(trade_history_df) > 0:
        print(trade_history_df.to_string(index=False))
    else:
        print("  No trades executed")
    
    print("\n" + "=" * 70)
    print(" Backtest Complete!")
    print("=" * 70)
    print(f"\n✅ Successfully ran backtest with {len(orders)} orders")
    print(f"✅ Generated {len(simple_output)} daily portfolio valuations")
    print(f"✅ Tracked {len(comprehensive_output)} position snapshots")


if __name__ == "__main__":
    main()
