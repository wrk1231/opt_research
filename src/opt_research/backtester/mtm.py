"""
Mark-to-market (MTM) valuation engine.

Provides helpers to value positions using bid/ask rules and generate
position-level reporting for the backtester.
"""

from datetime import date
from typing import Dict, List
import pandas as pd

from opt_research.backtester.portfolio import Portfolio, Position
from opt_research.backtester.market_data import MarketData


def calculate_mtm_price(units: float, bid: float, ask: float) -> float:
    """Return the MTM price based on position direction."""
    if units > 0:
        return bid  # Long: would sell at bid
    if units < 0:
        return ask  # Short: would buy at ask
    return (bid + ask) / 2  # Flat: use mid


def calculate_position_mtm(position: Position, bid: float, ask: float, mid: float) -> Dict[str, float]:
    """Compute MTM metrics for a single position."""
    mtm_price = calculate_mtm_price(position.units, bid, ask)
    position_value = position.units * mtm_price
    unrealized_pnl = position_value - position.total_cost
    return {
        'units': position.units,
        'bid': bid,
        'ask': ask,
        'mid': mid,
        'mtm_price': mtm_price,
        'position_value': position_value,
        'unrealized_pnl': unrealized_pnl,
        'transaction_costs': position.transaction_costs,
    }


def calculate_portfolio_value(portfolio: Portfolio, market_data: MarketData, trading_date: date) -> float:
    """Return total portfolio value (cash plus MTM of all positions)."""
    total_position_value = 0.0
    for option_name, position in portfolio.get_all_positions().items():
        quote = market_data.get_option_quote(trading_date, option_name)
        if quote is None:
            continue
        mtm_metrics = calculate_position_mtm(position, quote['bid'], quote['ask'], quote['mid'])
        total_position_value += mtm_metrics['position_value']
    return portfolio.cash + total_position_value


def create_comprehensive_output(portfolio: Portfolio, market_data: MarketData, trading_date: date) -> List[Dict]:
    """Return position-level MTM records for a valuation date."""
    positions = portfolio.get_all_positions()
    if not positions:
        return []

    portfolio_value = calculate_portfolio_value(portfolio, market_data, trading_date)
    records: List[Dict] = []

    for option_name, position in positions.items():
        quote = market_data.get_option_quote(trading_date, option_name)
        if quote is None:
            continue

        mtm_metrics = calculate_position_mtm(position, quote['bid'], quote['ask'], quote['mid'])
        days_to_expiry = (quote['expiration'] - trading_date).days
        intrinsic = max(0.0, quote['underlying'] - quote['strike']) if quote['option_type'] == 'call' else max(0.0, quote['strike'] - quote['underlying'])
        weight = (mtm_metrics['position_value'] / portfolio_value * 100) if portfolio_value != 0 else 0.0

        records.append({
            'date': trading_date,
            'option_name': option_name,
            'option_type': quote['option_type'],
            'units': mtm_metrics['units'],
            'bid': quote['bid'],
            'ask': quote['ask'],
            'mid': quote['mid'],
            'mtm_price': mtm_metrics['mtm_price'],
            'position_value': mtm_metrics['position_value'],
            'unrealized_pnl': mtm_metrics['unrealized_pnl'],
            'transaction_cost': mtm_metrics['transaction_costs'],
            'weight': weight,
            'expiration': quote['expiration'],
            'strike': quote['strike'],
            'days_to_expiry': days_to_expiry,
            'underlying_price': quote['underlying'],
            'intrinsic_value': intrinsic,
        })

    return records


if __name__ == "__main__":
    print("MTM module loaded for manual checks.")
