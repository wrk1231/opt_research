"""
Tests for execution module.

Tests trade execution logic, price calculation, and order validation.
"""

import pytest
import pandas as pd
from datetime import date
from opt_research.backtester.execution import (
    calculate_execution_price,
    execute_orders,
    validate_orders
)
from opt_research.backtester.portfolio import Portfolio
from opt_research.backtester.market_data import MarketData


class TestCalculateExecutionPrice:
    """Test execution price calculation."""
    
    def test_buy_at_ask(self):
        """Test buying executes at ask price."""
        price = calculate_execution_price(10.0, 20.0, 20.5)
        assert price == 20.5
    
    def test_sell_at_bid(self):
        """Test selling executes at bid price."""
        price = calculate_execution_price(-10.0, 20.0, 20.5)
        assert price == 20.0
    
    def test_zero_delta(self):
        """Test zero delta returns mid price."""
        price = calculate_execution_price(0.0, 20.0, 20.5)
        assert price == 20.25


class TestValidateOrders:
    """Test order validation."""
    
    def test_valid_orders(self):
        """Test that valid orders pass validation."""
        orders_df = pd.DataFrame({
            'option_name': ['C_20260107_1000'],
            'target_units': [10.0]
        })
        
        # Should not raise any exception
        validate_orders(orders_df)
    
    def test_duplicate_orders_raises_error(self):
        """Test that duplicate option names raise error."""
        orders_df = pd.DataFrame({
            'option_name': ['C_20260107_1000', 'C_20260107_1000'],
            'target_units': [10.0, 5.0]
        })
        
        with pytest.raises(ValueError, match="Duplicate"):
            validate_orders(orders_df)
    
    def test_missing_columns_raises_error(self):
        """Test that missing required columns raise error."""
        orders_df = pd.DataFrame({
            'option_name': ['C_20260107_1000']
        })
        
        with pytest.raises(ValueError, match="missing required columns"):
            validate_orders(orders_df)
    
    def test_empty_orders(self):
        """Test that empty orders DataFrame is valid."""
        orders_df = pd.DataFrame({
            'option_name': [],
            'target_units': []
        })
        
        # Should not raise any exception
        validate_orders(orders_df)


class TestExecuteOrders:
    """Test order execution."""
    
    @pytest.fixture
    def market_data(self):
        """Create MarketData instance."""
        return MarketData("data/synthetic_options.csv")
    
    @pytest.fixture
    def portfolio(self):
        """Create Portfolio instance."""
        return Portfolio(initial_cash=10_000_000.0)
    
    def test_execute_single_buy(self, portfolio, market_data):
        """Test executing a single buy order."""
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        option_name = options_df.iloc[0]['option_name']
        
        orders_df = pd.DataFrame({
            'date': [trading_date],
            'option_name': [option_name],
            'target_units': [10.0]
        })
        
        initial_cash = portfolio.cash
        execute_orders(portfolio, market_data, trading_date, orders_df)
        
        # Check position created
        pos = portfolio.get_position(option_name)
        assert pos is not None
        assert pos.units == 10.0
        
        # Check cash decreased (bought at ask)
        assert portfolio.cash < initial_cash
    
    def test_execute_single_sell(self, portfolio, market_data):
        """Test executing a single sell order."""
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        option_name = options_df.iloc[0]['option_name']
        
        # First buy
        portfolio.update_position(option_name, 10.0, 25.0, 2.5)
        
        # Then sell
        orders_df = pd.DataFrame({
            'date': [trading_date],
            'option_name': [option_name],
            'target_units': [5.0]  # Target 5, currently 10, so sell 5
        })
        
        execute_orders(portfolio, market_data, trading_date, orders_df)
        
        pos = portfolio.get_position(option_name)
        assert pos.units == 5.0
    
    def test_execute_multiple_orders(self, portfolio, market_data):
        """Test executing multiple orders on same date."""
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        option1 = options_df.iloc[0]['option_name']
        option2 = options_df.iloc[1]['option_name']
        
        orders_df = pd.DataFrame({
            'date': [trading_date, trading_date],
            'option_name': [option1, option2],
            'target_units': [10.0, 5.0]
        })
        
        execute_orders(portfolio, market_data, trading_date, orders_df)
        
        assert portfolio.get_position(option1).units == 10.0
        assert portfolio.get_position(option2).units == 5.0
    
    def test_execute_short_position(self, portfolio, market_data):
        """Test executing a short sell order."""
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        option_name = options_df.iloc[0]['option_name']
        
        orders_df = pd.DataFrame({
            'date': [trading_date],
            'option_name': [option_name],
            'target_units': [-10.0]  # Short position
        })
        
        initial_cash = portfolio.cash
        execute_orders(portfolio, market_data, trading_date, orders_df)
        
        pos = portfolio.get_position(option_name)
        assert pos.units == -10.0
        
        # Cash should increase (received from short)
        assert portfolio.cash > initial_cash
    
    def test_execute_close_position(self, portfolio, market_data):
        """Test closing a position completely."""
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        option_name = options_df.iloc[0]['option_name']
        
        # Open position
        portfolio.update_position(option_name, 10.0, 25.0, 2.5)
        
        # Close position
        orders_df = pd.DataFrame({
            'date': [trading_date],
            'option_name': [option_name],
            'target_units': [0.0]  # Target 0, currently 10, so sell 10
        })
        
        execute_orders(portfolio, market_data, trading_date, orders_df)
        
        pos = portfolio.get_position(option_name)
        assert pos.units == 0.0
    
    def test_transaction_history_recorded(self, portfolio, market_data):
        """Test that transactions are recorded in history."""
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        option_name = options_df.iloc[0]['option_name']
        
        orders_df = pd.DataFrame({
            'date': [trading_date],
            'option_name': [option_name],
            'target_units': [10.0]
        })
        
        execute_orders(portfolio, market_data, trading_date, orders_df)
        
        history = portfolio.get_transaction_history()
        assert len(history) == 1
        assert history.iloc[0]['option_name'] == option_name


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
