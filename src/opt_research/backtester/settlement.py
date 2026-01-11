"""
Option settlement logic for expiration handling.

This module handles cash settlement of expired options based on
intrinsic value at expiration.
"""

from datetime import date
from typing import List, Dict, Union

from opt_research.backtester.portfolio import Portfolio
from opt_research.backtester.market_data import MarketData


def calculate_settlement_value(
    option_type: str, underlying_price: float, strike: float
) -> float:
    """
    Calculate settlement value (intrinsic value) for an option at expiration.
    
    Args:
        option_type: 'call' or 'put'
        underlying_price: Final underlying price at expiration
        strike: Option strike price
        
    Returns:
        Settlement value per unit (intrinsic value)
        
    Example:
        >>> calculate_settlement_value('call', 1050.0, 1000.0)  # ITM call
        50.0
        >>> calculate_settlement_value('call', 950.0, 1000.0)  # OTM call
        0.0
        >>> calculate_settlement_value('put', 950.0, 1000.0)  # ITM put
        50.0
        >>> calculate_settlement_value('put', 1050.0, 1000.0)  # OTM put
        0.0
    """
    if option_type == 'call':
        return max(0.0, underlying_price - strike)
    elif option_type == 'put':
        return max(0.0, strike - underlying_price)
    else:
        raise ValueError(f"Invalid option_type: {option_type}")


def settle_expired_options(
    portfolio: Portfolio,
    market_data: MarketData,
    trading_date: date,
    return_reports: bool = False,
) -> Union[int, List[Dict]]:
    """
    Settle all options that expire on the trading date.
    
    Finds all positions expiring today, calculates their settlement values,
    and processes cash settlement.
    
    Args:
        portfolio: Portfolio object to update
        market_data: MarketData for price lookups
        trading_date: Current trading date (expiration date)
        
    Returns:
        List of settlement reports (dicts with settlement details)
    """
    settlement_reports: List[Dict] = []
    
    # Get all current positions
    positions = portfolio.get_all_positions()
    
    if not positions:
        return 0 if not return_reports else settlement_reports
    
    # Get underlying price for today
    underlying_price = market_data.get_underlying_price(trading_date)
    if underlying_price is None:
        # No market data for this date - can't settle
        return 0 if not return_reports else settlement_reports
    
    # Check each position for expiration
    positions_to_settle = []
    for option_name, position in positions.items():
        # Parse option name to get expiration
        from opt_research.backtester.market_data import parse_option_name
        parsed = parse_option_name(option_name)
        expiration = parsed['expiration']
        strike = parsed['strike']
        
        # Get option type from the name prefix
        option_type = 'call' if option_name.startswith('C_') else 'put'
        
        # Check if expiring today
        if expiration == trading_date:
            positions_to_settle.append({
                'option_name': option_name,
                'position': position,
                'option_type': option_type,
                'strike': strike,
                'expiration': expiration,
            })
    
    # Settle each expiring position
    for item in positions_to_settle:
        option_name = item['option_name']
        position = item['position']
        option_type = item['option_type']
        strike = item['strike']
        
        # Calculate settlement value
        settlement_value = calculate_settlement_value(
            option_type, underlying_price, strike
        )
        
        # Settle position
        portfolio.settle_option(
            trading_date=trading_date,
            option_name=option_name,
            settlement_value=settlement_value
        )
        
        # Create settlement report
        settlement_reports.append({
            'date': trading_date,
            'option_name': option_name,
            'option_type': option_type,
            'units': position.units,
            'strike': strike,
            'underlying_price': underlying_price,
            'settlement_value': settlement_value,
            'cash_settlement': position.units * settlement_value,
        })
    
    return settlement_reports if return_reports else len(settlement_reports)


if __name__ == "__main__":
    """Smoke test for settlement module."""
    print("Testing settlement module...")
    
    # Test calculate_settlement_value
    # Call options
    assert calculate_settlement_value('call', 1050.0, 1000.0) == 50.0  # ITM
    assert calculate_settlement_value('call', 1000.0, 1000.0) == 0.0   # ATM
    assert calculate_settlement_value('call', 950.0, 1000.0) == 0.0    # OTM
    print("✓ calculate_settlement_value works for calls")
    
    # Put options
    assert calculate_settlement_value('put', 950.0, 1000.0) == 50.0    # ITM
    assert calculate_settlement_value('put', 1000.0, 1000.0) == 0.0    # ATM
    assert calculate_settlement_value('put', 1050.0, 1000.0) == 0.0    # OTM
    print("✓ calculate_settlement_value works for puts")
    
    # Test settle_expired_options integration
    import os
    csv_path = "data/synthetic_options.csv"
    if os.path.exists(csv_path):
        from opt_research.backtester.market_data import MarketData
        from opt_research.backtester.portfolio import Portfolio
        
        md = MarketData(csv_path)
        portfolio = Portfolio(initial_cash=1_000_000.0)
        
        # Find an option expiring on the second date
        first_date = md.dates[0]
        options_on_first = md.get_options_on_date(first_date)
        
        # Get an option expiring soon
        expiring_soon = options_on_first[
            options_on_first['expiration'] == options_on_first['expiration'].min()
        ].iloc[0]
        
        option_name = expiring_soon['option_name']
        expiration_date = expiring_soon['expiration']
        
        # Buy the option
        portfolio.execute_trade(
            trading_date=first_date,
            option_name=option_name,
            delta_units=10.0,
            execution_price=expiring_soon['ask'],
            bid=expiring_soon['bid'],
            ask=expiring_soon['ask'],
        )
        
        assert option_name in portfolio.positions
        print(f"✓ Opened position in {option_name} expiring {expiration_date}")
        
        # Settle on expiration date
        reports = settle_expired_options(portfolio, md, expiration_date)
        
        if reports:
            assert len(reports) == 1
            assert reports[0]['option_name'] == option_name
            assert option_name not in portfolio.positions
            print(f"✓ Settled {option_name} on expiration")
            print(f"  Settlement value: {reports[0]['settlement_value']:.2f}")
            print(f"  Cash settlement: {reports[0]['cash_settlement']:.2f}")
        else:
            print(f"⚠ No settlement occurred (option may not be in market data on expiration)")
        
        print("\n✅ All settlement tests passed!")
    else:
        print(f"⚠ CSV file not found at {csv_path} - skipping integration test")
        print("✅ Basic tests passed!")
