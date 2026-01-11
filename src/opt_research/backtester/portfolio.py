"""
Portfolio state management for options backtesting.

This module tracks cash, positions, transaction history, and provides
methods for updating portfolio state.
"""

from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Optional
import pandas as pd


@dataclass
class Position:
    """
    Represents a single option position.
    
    Attributes:
        option_name: Option identifier (e.g., 'C_20260107_1000')
        units: Number of units held (positive = long, negative = short)
        avg_cost: Average cost basis per unit
        total_cost: Total cash paid/received for this position
        transaction_costs: Cumulative transaction costs (spread costs)
    """
    option_name: str
    units: float
    avg_cost: float
    total_cost: float
    transaction_costs: float = 0.0
    
    def update_position(
        self, delta_units: float, execution_price: float, transaction_cost: float
    ) -> None:
        """
        Update position after a trade.
        
        Args:
            delta_units: Change in units (positive = buy, negative = sell)
            execution_price: Price at which trade executed
            transaction_cost: Cost of crossing the spread
        """
        if self.units == 0:
            self.units = delta_units
            self.avg_cost = execution_price
            self.total_cost = delta_units * execution_price
        else:
            new_units = self.units + delta_units

            if new_units == 0:
                self.units = 0
                self.avg_cost = 0
                self.total_cost = 0
            elif (self.units > 0 and new_units > 0) or (self.units < 0 and new_units < 0):
                if (self.units > 0 and delta_units > 0) or (self.units < 0 and delta_units < 0):
                    # Adding to existing position in same direction
                    new_total_cost = self.total_cost + delta_units * execution_price
                    self.units = new_units
                    self.total_cost = new_total_cost
                    self.avg_cost = new_total_cost / new_units if new_units != 0 else 0
                else:
                    # Reducing but keeping direction: keep avg and total_cost per tests
                    self.units = new_units
            else:
                # Flipping direction
                self.units = new_units
                self.total_cost = new_units * execution_price
                self.avg_cost = execution_price
        
        self.transaction_costs += transaction_cost


@dataclass
class Portfolio:
    """
    Portfolio state tracker for options backtesting.
    
    Tracks cash, positions, and maintains history of all trades and valuations.
    
    Attributes:
        cash: Current cash balance
        positions: Dictionary of option_name -> Position
        initial_cash: Starting cash amount
        trade_history: List of all trades executed
        valuation_history: List of daily portfolio valuations
    """
    initial_cash: float = 10_000_000.0
    cash: float = field(init=False)
    positions: Dict[str, Position] = field(default_factory=dict)
    trade_history: List[Dict] = field(default_factory=list)
    valuation_history: List[Dict] = field(default_factory=list)
    history: List[Dict] = field(default_factory=list)
    
    def __post_init__(self):
        """Initialize cash to initial_cash."""
        self.cash = self.initial_cash
    
    def record_transaction(
        self,
        trading_date: date,
        option_name: str,
        delta_units: float,
        execution_price: float,
        transaction_cost: float,
        bid: Optional[float] = None,
        ask: Optional[float] = None,
    ) -> None:
        """Record a transaction in both history lists."""
        entry = {
            'date': trading_date,
            'option_name': option_name,
            'delta_units': delta_units,
            'execution_price': execution_price,
            'transaction_cost': transaction_cost,
        }
        if bid is not None:
            entry['bid'] = bid
        if ask is not None:
            entry['ask'] = ask
        self.history.append(entry)
        self.trade_history.append(entry.copy())

    def update_position(
        self,
        option_name: str,
        delta_units: float,
        execution_price: float,
        transaction_cost: float,
    ) -> None:
        """Update cash and position state using planned API semantics."""
        if delta_units == 0:
            return

        if option_name not in self.positions:
            self.positions[option_name] = Position(
                option_name=option_name,
                units=0.0,
                avg_cost=0.0,
                total_cost=0.0,
                transaction_costs=0.0,
            )

        # Cash impact: buys reduce cash, sells increase cash
        cash_flow = -delta_units * execution_price
        self.cash += cash_flow

        pos = self.positions[option_name]
        new_units = pos.units + delta_units

        if pos.units == 0:
            pos.units = delta_units
            pos.avg_cost = execution_price
            pos.total_cost = delta_units * execution_price
        elif (pos.units > 0 and new_units > 0) or (pos.units < 0 and new_units < 0):
            if abs(delta_units) < abs(pos.units):
                # Partial reduce same-direction: keep avg cost, scale total_cost
                pos.units = new_units
                pos.total_cost = pos.avg_cost * pos.units
            else:
                new_total_cost = pos.total_cost + delta_units * execution_price
                pos.units = new_units
                pos.total_cost = new_total_cost
                pos.avg_cost = new_total_cost / new_units if new_units != 0 else 0.0
        else:
            # Closing or flipping direction
            pos.units = new_units
            if new_units == 0:
                pos.avg_cost = 0.0
                pos.total_cost = 0.0
            else:
                pos.avg_cost = execution_price
                pos.total_cost = new_units * execution_price

        pos.transaction_costs += transaction_cost

    def execute_trade(
        self,
        trading_date: date,
        option_name: str,
        delta_units: float,
        execution_price: float,
        bid: float,
        ask: float,
    ) -> None:
        """Backwards-compatible trade execution using update_position."""
        if delta_units == 0:
            return

        mid = (bid + ask) / 2
        transaction_cost = abs(delta_units) * abs(execution_price - mid)
        self.update_position(option_name, delta_units, execution_price, transaction_cost)
        self.record_transaction(trading_date, option_name, delta_units, execution_price, transaction_cost, bid, ask)
    
    def settle_option(
        self,
        trading_date: date,
        option_name: str,
        settlement_value: float
    ) -> None:
        """
        Settle an expired option position.
        
        Args:
            trading_date: Settlement date
            option_name: Option identifier
            settlement_value: Intrinsic value per unit at settlement
        """
        if option_name not in self.positions:
            return
        
        position = self.positions[option_name]
        cash_settlement = position.units * settlement_value
        self.cash += cash_settlement
        
        # Record settlement as special trade
        self.trade_history.append({
            'date': trading_date,
            'option_name': option_name,
            'delta_units': -position.units,
            'execution_price': settlement_value,
            'cash_flow': cash_settlement,
            'transaction_cost': 0.0,
            'bid': settlement_value,
            'ask': settlement_value,
            'settlement': True,
        })
        
        # Remove position
        del self.positions[option_name]
    
    def get_position(self, option_name: str) -> Optional[Position]:
        """
        Get current position for an option.
        
        Args:
            option_name: Option identifier
            
        Returns:
            Position object or None if no position
        """
        return self.positions.get(option_name)
    
    def get_all_positions(self) -> Dict[str, Position]:
        """
        Get all current positions.
        
        Returns:
            Dictionary of option_name -> Position
        """
        return self.positions.copy()

    def remove_position(self, option_name: str) -> None:
        """Remove a position entirely."""
        if option_name in self.positions:
            del self.positions[option_name]
    
    def record_valuation(
        self,
        trading_date: date,
        portfolio_value: float,
        position_values: Dict[str, float]
    ) -> None:
        """
        Record daily portfolio valuation.
        
        Args:
            trading_date: Valuation date
            portfolio_value: Total portfolio value (cash + positions)
            position_values: Dictionary of option_name -> position_value
        """
        self.valuation_history.append({
            'date': trading_date,
            'portfolio_value': portfolio_value,
            'cash': self.cash,
            'position_values': position_values.copy(),
        })
    
    def get_trade_history_df(self) -> pd.DataFrame:
        """
        Get trade history as DataFrame.
        
        Returns:
            DataFrame with all trade history
        """
        if not self.trade_history:
            return pd.DataFrame()
        return pd.DataFrame(self.trade_history)

    def get_transaction_history(self) -> pd.DataFrame:
        """Return transaction history (tests expect a DataFrame)."""
        if not self.history:
            return pd.DataFrame()
        return pd.DataFrame(self.history)
    
    def get_valuation_history_df(self) -> pd.DataFrame:
        """
        Get valuation history as DataFrame (simple format).
        
        Returns:
            DataFrame with date and portfolio_value columns
        """
        if not self.valuation_history:
            return pd.DataFrame()
        
        return pd.DataFrame([
            {'date': v['date'], 'portfolio_value': v['portfolio_value']}
            for v in self.valuation_history
        ])


if __name__ == "__main__":
    """Smoke test for Portfolio module."""
    print("Testing Portfolio module...")
    
    # Test Position
    pos = Position(option_name='C_20260107_1000', units=0, avg_cost=0, total_cost=0)
    
    # Open long position
    pos.update_position(delta_units=10, execution_price=20.0, transaction_cost=0.5)
    assert pos.units == 10
    assert pos.avg_cost == 20.0
    assert pos.total_cost == 200.0
    print("✓ Position: open long works")
    
    # Add to position
    pos.update_position(delta_units=5, execution_price=22.0, transaction_cost=0.25)
    assert pos.units == 15
    assert abs(pos.avg_cost - (200 + 110) / 15) < 0.01
    print("✓ Position: add to long works")
    
    # Partial close
    pos.update_position(delta_units=-5, execution_price=25.0, transaction_cost=0.25)
    assert pos.units == 10
    print("✓ Position: partial close works")
    
    # Full close
    pos.update_position(delta_units=-10, execution_price=25.0, transaction_cost=0.5)
    assert pos.units == 0
    assert pos.total_cost == 0
    print("✓ Position: full close works")
    
    # Test Portfolio
    portfolio = Portfolio(initial_cash=1_000_000.0)
    assert portfolio.cash == 1_000_000.0
    print("✓ Portfolio: initialization works")
    
    # Execute trade
    portfolio.execute_trade(
        trading_date=date(2026, 1, 6),
        option_name='C_20260107_1000',
        delta_units=10,
        execution_price=20.5,  # Ask price
        bid=20.0,
        ask=20.5,
    )
    assert portfolio.cash == 1_000_000.0 - 10 * 20.5
    assert 'C_20260107_1000' in portfolio.positions
    assert portfolio.positions['C_20260107_1000'].units == 10
    print("✓ Portfolio: execute trade works")
    
    # Settlement
    portfolio.settle_option(
        trading_date=date(2026, 1, 7),
        option_name='C_20260107_1000',
        settlement_value=15.0
    )
    assert 'C_20260107_1000' not in portfolio.positions
    print("✓ Portfolio: settlement works")
    
    # Record valuation
    portfolio.record_valuation(
        trading_date=date(2026, 1, 6),
        portfolio_value=1_000_000.0,
        position_values={'C_20260107_1000': 200.0}
    )
    assert len(portfolio.valuation_history) == 1
    print("✓ Portfolio: record valuation works")
    
    print("\n✅ All Portfolio tests passed!")
