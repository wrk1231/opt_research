"""
Trade execution logic for options backtesting.

This module handles the execution of trades at correct bid/ask prices,
calculating transaction costs and determining execution prices.
"""

from datetime import date
from typing import Dict, List, Tuple
import pandas as pd

from opt_research.backtester.portfolio import Portfolio
from opt_research.backtester.market_data import MarketData


def calculate_execution_price(
    delta_units: float, bid: float, ask: float
) -> float:
    """
    Determine execution price based on trade direction.
    
    Buy (delta_units > 0): Execute at ASK (pay higher price)
    Sell (delta_units < 0): Execute at BID (receive lower price)
    
    Args:
        delta_units: Change in position (positive = buy, negative = sell)
        bid: Current bid price
        ask: Current ask price
        
    Returns:
        Execution price as float
        
    Example:
        >>> calculate_execution_price(10, 20.0, 20.5)  # Buy 10 units
        20.5
        >>> calculate_execution_price(-10, 20.0, 20.5)  # Sell 10 units
        20.0
    """
    if delta_units > 0:
        return ask  # Buying: pay ask
    elif delta_units < 0:
        return bid  # Selling: receive bid
    else:
        return (bid + ask) / 2  # Zero trade: return mid (shouldn't happen)


def execute_orders(
    portfolio: Portfolio,
    market_data: MarketData,
    trading_date: date,
    orders: pd.DataFrame
) -> List[Dict]:
    """
    Execute all orders for a trading date.
    
    Orders specify target positions. This function calculates the delta
    from current positions and executes trades at correct bid/ask prices.
    
    Args:
        portfolio: Portfolio object to update
        market_data: MarketData object for price lookups
        trading_date: Date to execute trades
        orders: DataFrame with columns ['option_name', 'target_units']
        
    Returns:
        List of execution reports (dicts with trade details)
        
    Raises:
        ValueError: If option not found in market data
    """
    execution_reports = []
    
    if orders.empty:
        return execution_reports
    
    for _, row in orders.iterrows():
        option_name = row['option_name']
        target_units = float(row['target_units'])
        
        # Get current position
        position = portfolio.get_position(option_name)
        current_units = position.units if position else 0.0
        
        # Calculate delta
        delta_units = target_units - current_units
        
        if abs(delta_units) < 1e-9:
            # No change needed
            continue
        
        # Get market quote
        quote = market_data.get_option_quote(trading_date, option_name)
        if quote is None:
            raise ValueError(
                f"Option {option_name} not found in market data on {trading_date}"
            )
        
        bid = quote['bid']
        ask = quote['ask']
        
        # Determine execution price
        execution_price = calculate_execution_price(delta_units, bid, ask)
        
        # Execute trade
        portfolio.execute_trade(
            trading_date=trading_date,
            option_name=option_name,
            delta_units=delta_units,
            execution_price=execution_price,
            bid=bid,
            ask=ask,
        )
        
        # Create execution report
        execution_reports.append({
            'date': trading_date,
            'option_name': option_name,
            'current_units': current_units,
            'target_units': target_units,
            'delta_units': delta_units,
            'execution_price': execution_price,
            'bid': bid,
            'ask': ask,
            'cash_impact': -delta_units * execution_price,
        })
    
    return execution_reports


def validate_orders(orders: pd.DataFrame) -> None:
    """
    Validate that orders DataFrame has correct structure.
    
    Args:
        orders: DataFrame to validate
        
    Raises:
        ValueError: If orders DataFrame is invalid
    """
    required_cols = ['option_name', 'target_units']
    missing = set(required_cols) - set(orders.columns)
    if missing:
        raise ValueError(f"Orders missing required columns: {missing}")
    
    # Check for duplicates
    if orders['option_name'].duplicated().any():
        duplicates = orders[orders['option_name'].duplicated()]['option_name'].tolist()
        raise ValueError(f"Duplicate orders for same option: {duplicates}")


if __name__ == "__main__":
    """Smoke test for execution module."""
    print("Testing execution module...")
    
    # Test calculate_execution_price
    assert calculate_execution_price(10, 20.0, 20.5) == 20.5  # Buy at ask
    assert calculate_execution_price(-10, 20.0, 20.5) == 20.0  # Sell at bid
    print("✓ calculate_execution_price works")
    
    # Test validate_orders
    valid_orders = pd.DataFrame({
        'option_name': ['C_20260107_1000', 'C_20260108_1000'],
        'target_units': [10.0, 5.0]
    })
    validate_orders(valid_orders)
    print("✓ validate_orders accepts valid orders")
    
    try:
        invalid_orders = pd.DataFrame({
            'option_name': ['C_20260107_1000', 'C_20260107_1000'],
            'target_units': [10.0, 5.0]
        })
        validate_orders(invalid_orders)
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "Duplicate" in str(e)
        print("✓ validate_orders detects duplicates")
    
    # Test execute_orders integration (requires market data)
    import os
    csv_path = "data/synthetic_options.csv"
    if os.path.exists(csv_path):
        from opt_research.backtester.market_data import MarketData
        from opt_research.backtester.portfolio import Portfolio
        
        md = MarketData(csv_path)
        portfolio = Portfolio(initial_cash=1_000_000.0)
        
        # Create sample order
        trading_date = md.dates[0]
        options_on_date = md.get_options_on_date(trading_date)
        sample_option = options_on_date['option_name'].iloc[0]
        
        orders = pd.DataFrame({
            'option_name': [sample_option],
            'target_units': [10.0]
        })
        
        # Execute
        reports = execute_orders(portfolio, md, trading_date, orders)
        
        assert len(reports) == 1
        assert reports[0]['delta_units'] == 10.0
        assert sample_option in portfolio.positions
        print(f"✓ execute_orders works: bought {sample_option}")
        
        # Execute closing order
        orders_close = pd.DataFrame({
            'option_name': [sample_option],
            'target_units': [0.0]
        })
        reports_close = execute_orders(portfolio, md, trading_date, orders_close)
        assert len(reports_close) == 1
        assert reports_close[0]['delta_units'] == -10.0
        assert sample_option not in portfolio.positions
        print(f"✓ execute_orders works: sold {sample_option}")
        
        print("\n✅ All execution tests passed!")
    else:
        print(f"⚠ CSV file not found at {csv_path} - skipping integration test")
        print("✅ Basic tests passed!")
