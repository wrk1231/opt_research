"""
Tests for portfolio module.

Tests portfolio state management, position tracking, and transaction history.
"""

import pytest
from datetime import date
from opt_research.backtester.portfolio import Portfolio, Position


class TestPosition:
    """Test Position class."""
    
    def test_create_position(self):
        """Test creating a new position."""
        pos = Position(
            option_name='C_20260107_1000',
            units=10.0,
            avg_cost=25.0,
            total_cost=250.0,
            transaction_costs=5.0
        )
        assert pos.option_name == 'C_20260107_1000'
        assert pos.units == 10.0
        assert pos.avg_cost == 25.0
        assert pos.total_cost == 250.0
        assert pos.transaction_costs == 5.0
    
    def test_update_position_from_zero(self):
        """Test updating position from zero (opening position)."""
        pos = Position('C_20260107_1000', 0.0, 0.0, 0.0)
        pos.update_position(10.0, 25.0, 2.5)
        
        assert pos.units == 10.0
        assert pos.avg_cost == 25.0
        assert pos.total_cost == 250.0
        assert pos.transaction_costs == 2.5
    
    def test_update_position_increase(self):
        """Test increasing an existing position."""
        pos = Position('C_20260107_1000', 10.0, 25.0, 250.0, 2.5)
        pos.update_position(5.0, 26.0, 1.25)
        
        assert pos.units == 15.0
        assert pos.avg_cost == pytest.approx(25.333333, rel=1e-5)
        assert pos.total_cost == 380.0
        assert pos.transaction_costs == 3.75
    
    def test_update_position_decrease(self):
        """Test decreasing an existing position."""
        pos = Position('C_20260107_1000', 10.0, 25.0, 250.0, 2.5)
        pos.update_position(-5.0, 24.0, 1.25)
        
        assert pos.units == 5.0
        assert pos.avg_cost == 25.0  # Average cost doesn't change on sell
        assert pos.total_cost == 250.0  # Total cost doesn't change on sell
        assert pos.transaction_costs == 3.75
    
    def test_update_position_close(self):
        """Test closing a position completely."""
        pos = Position('C_20260107_1000', 10.0, 25.0, 250.0, 2.5)
        pos.update_position(-10.0, 26.0, 2.5)
        
        assert pos.units == 0.0
        assert pos.transaction_costs == 5.0
    
    def test_update_position_short(self):
        """Test opening a short position."""
        pos = Position('C_20260107_1000', 0.0, 0.0, 0.0)
        pos.update_position(-10.0, 25.0, 2.5)
        
        assert pos.units == -10.0
        assert pos.avg_cost == 25.0
        assert pos.total_cost == -250.0
        assert pos.transaction_costs == 2.5


class TestPortfolio:
    """Test Portfolio class."""
    
    def test_create_portfolio(self):
        """Test creating a new portfolio."""
        portfolio = Portfolio(initial_cash=10_000_000.0)
        assert portfolio.cash == 10_000_000.0
        assert len(portfolio.positions) == 0
        assert len(portfolio.history) == 0
    
    def test_get_position_nonexistent(self):
        """Test getting a position that doesn't exist."""
        portfolio = Portfolio()
        pos = portfolio.get_position('C_20260107_1000')
        assert pos is None
    
    def test_update_position_new(self):
        """Test updating a new position."""
        portfolio = Portfolio(initial_cash=10_000_000.0)
        portfolio.update_position('C_20260107_1000', 10.0, 25.0, 2.5)
        
        pos = portfolio.get_position('C_20260107_1000')
        assert pos is not None
        assert pos.units == 10.0
        assert pos.avg_cost == 25.0
        assert portfolio.cash == 10_000_000.0 - 250.0
    
    def test_update_position_existing(self):
        """Test updating an existing position."""
        portfolio = Portfolio(initial_cash=10_000_000.0)
        portfolio.update_position('C_20260107_1000', 10.0, 25.0, 2.5)
        portfolio.update_position('C_20260107_1000', 5.0, 26.0, 1.25)
        
        pos = portfolio.get_position('C_20260107_1000')
        assert pos.units == 15.0
        assert portfolio.cash == 10_000_000.0 - 250.0 - 130.0
    
    def test_remove_position(self):
        """Test removing a position."""
        portfolio = Portfolio()
        portfolio.update_position('C_20260107_1000', 10.0, 25.0, 2.5)
        portfolio.remove_position('C_20260107_1000')
        
        assert portfolio.get_position('C_20260107_1000') is None
        assert 'C_20260107_1000' not in portfolio.positions
    
    def test_get_all_positions(self):
        """Test getting all positions."""
        portfolio = Portfolio()
        portfolio.update_position('C_20260107_1000', 10.0, 25.0, 2.5)
        portfolio.update_position('C_20260110_1000', 5.0, 30.0, 1.25)
        
        positions = portfolio.get_all_positions()
        assert len(positions) == 2
        assert 'C_20260107_1000' in positions
        assert 'C_20260110_1000' in positions
    
    def test_record_transaction(self):
        """Test recording a transaction."""
        portfolio = Portfolio()
        portfolio.record_transaction(
            trading_date=date(2026, 1, 6),
            option_name='C_20260107_1000',
            delta_units=10.0,
            execution_price=25.0,
            transaction_cost=2.5
        )
        
        assert len(portfolio.history) == 1
        txn = portfolio.history[0]
        assert txn['date'] == date(2026, 1, 6)
        assert txn['option_name'] == 'C_20260107_1000'
        assert txn['delta_units'] == 10.0
        assert txn['execution_price'] == 25.0
        assert txn['transaction_cost'] == 2.5
    
    def test_get_transaction_history(self):
        """Test getting transaction history as DataFrame."""
        portfolio = Portfolio()
        portfolio.record_transaction(
            trading_date=date(2026, 1, 6),
            option_name='C_20260107_1000',
            delta_units=10.0,
            execution_price=25.0,
            transaction_cost=2.5
        )
        portfolio.record_transaction(
            trading_date=date(2026, 1, 7),
            option_name='C_20260107_1000',
            delta_units=-5.0,
            execution_price=26.0,
            transaction_cost=1.25
        )
        
        history_df = portfolio.get_transaction_history()
        assert len(history_df) == 2
        assert list(history_df['option_name']) == ['C_20260107_1000', 'C_20260107_1000']
    
    def test_cash_updates_correctly(self):
        """Test that cash updates correctly with trades."""
        portfolio = Portfolio(initial_cash=10_000_000.0)
        
        # Buy 10 units at 25.0
        portfolio.update_position('C_20260107_1000', 10.0, 25.0, 2.5)
        assert portfolio.cash == 10_000_000.0 - 250.0
        
        # Sell 5 units at 26.0
        portfolio.update_position('C_20260107_1000', -5.0, 26.0, 1.25)
        assert portfolio.cash == 10_000_000.0 - 250.0 + 130.0
        
        # Buy another option
        portfolio.update_position('C_20260110_1000', 5.0, 30.0, 1.25)
        assert portfolio.cash == 10_000_000.0 - 250.0 + 130.0 - 150.0
    
    def test_short_position_cash_flow(self):
        """Test cash flow for short positions."""
        portfolio = Portfolio(initial_cash=10_000_000.0)
        
        # Short 10 units at 25.0
        portfolio.update_position('C_20260107_1000', -10.0, 25.0, 2.5)
        assert portfolio.cash == 10_000_000.0 + 250.0  # Receive cash for short
        
        # Cover 10 units at 24.0
        portfolio.update_position('C_20260107_1000', 10.0, 24.0, 2.5)
        assert portfolio.cash == 10_000_000.0 + 250.0 - 240.0  # Pay to cover


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
