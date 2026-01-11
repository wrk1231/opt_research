"""
Tests for MTM (mark-to-market) module.

Tests portfolio valuation, MTM price calculation, and position analysis.
"""

import pytest
import pandas as pd
from datetime import date
from opt_research.backtester.mtm import (
    calculate_mtm_price,
    calculate_position_mtm,
    calculate_portfolio_value,
    create_comprehensive_output
)
from opt_research.backtester.portfolio import Portfolio, Position
from opt_research.backtester.market_data import MarketData


class TestCalculateMtmPrice:
    """Test MTM price calculation."""
    
    def test_long_position_uses_bid(self):
        """Test long position uses bid price."""
        price = calculate_mtm_price(10.0, 20.0, 20.5)
        assert price == 20.0
    
    def test_short_position_uses_ask(self):
        """Test short position uses ask price."""
        price = calculate_mtm_price(-10.0, 20.0, 20.5)
        assert price == 20.5
    
    def test_zero_position_uses_mid(self):
        """Test zero position uses mid price."""
        price = calculate_mtm_price(0.0, 20.0, 20.5)
        assert price == 20.25


class TestCalculatePositionMtm:
    """Test position MTM calculation."""
    
    def test_long_position_mtm(self):
        """Test MTM for long position."""
        pos = Position('C_20260107_1000', 10.0, 25.0, 250.0, 2.5)
        result = calculate_position_mtm(pos, 26.0, 27.0, 26.5)
        
        assert result['units'] == 10.0
        assert result['bid'] == 26.0
        assert result['ask'] == 27.0
        assert result['mid'] == 26.5
        assert result['mtm_price'] == 26.0  # Long uses bid
        assert result['position_value'] == 260.0
        assert result['unrealized_pnl'] == 10.0  # 260 - 250
        assert result['transaction_costs'] == 2.5
    
    def test_short_position_mtm(self):
        """Test MTM for short position."""
        pos = Position('C_20260107_1000', -10.0, 25.0, -250.0, 2.5)
        result = calculate_position_mtm(pos, 26.0, 27.0, 26.5)
        
        assert result['units'] == -10.0
        assert result['mtm_price'] == 27.0  # Short uses ask
        assert result['position_value'] == -270.0  # -10 * 27
        assert result['unrealized_pnl'] == -20.0  # -270 - (-250)
    
    def test_zero_position_mtm(self):
        """Test MTM for zero position."""
        pos = Position('C_20260107_1000', 0.0, 0.0, 0.0, 0.0)
        result = calculate_position_mtm(pos, 26.0, 27.0, 26.5)
        
        assert result['position_value'] == 0.0
        assert result['unrealized_pnl'] == 0.0


class TestCalculatePortfolioValue:
    """Test portfolio value calculation."""
    
    @pytest.fixture
    def market_data(self):
        """Create MarketData instance."""
        return MarketData("data/synthetic_options.csv")
    
    @pytest.fixture
    def portfolio(self):
        """Create Portfolio instance."""
        return Portfolio(initial_cash=10_000_000.0)
    
    def test_portfolio_value_no_positions(self, portfolio, market_data):
        """Test portfolio value with no positions."""
        trading_date = market_data.dates[0]
        value = calculate_portfolio_value(portfolio, market_data, trading_date)
        
        assert value == 10_000_000.0  # Just cash
    
    def test_portfolio_value_with_position(self, portfolio, market_data):
        """Test portfolio value with one position."""
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        option_name = options_df.iloc[0]['option_name']
        
        # Open position: buy 10 units at 25.0
        portfolio.update_position(option_name, 10.0, 25.0, 2.5)
        
        # Get current quote
        quote = market_data.get_option_quote(trading_date, option_name)
        
        # Portfolio value = cash + position value
        # Position value = 10 * bid (long position)
        expected_value = portfolio.cash + 10.0 * quote['bid']
        
        value = calculate_portfolio_value(portfolio, market_data, trading_date)
        assert value == pytest.approx(expected_value)
    
    def test_portfolio_value_multiple_positions(self, portfolio, market_data):
        """Test portfolio value with multiple positions."""
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        option1 = options_df.iloc[0]['option_name']
        option2 = options_df.iloc[1]['option_name']
        
        # Open two positions
        portfolio.update_position(option1, 10.0, 25.0, 2.5)
        portfolio.update_position(option2, 5.0, 30.0, 1.25)
        
        # Get quotes
        quote1 = market_data.get_option_quote(trading_date, option1)
        quote2 = market_data.get_option_quote(trading_date, option2)
        
        # Calculate expected value
        position_value = 10.0 * quote1['bid'] + 5.0 * quote2['bid']
        expected_value = portfolio.cash + position_value
        
        value = calculate_portfolio_value(portfolio, market_data, trading_date)
        assert value == pytest.approx(expected_value)
    
    def test_portfolio_value_short_position(self, portfolio, market_data):
        """Test portfolio value with short position."""
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        option_name = options_df.iloc[0]['option_name']
        
        # Open short position: sell 10 units at 25.0
        portfolio.update_position(option_name, -10.0, 25.0, 2.5)
        
        # Get current quote
        quote = market_data.get_option_quote(trading_date, option_name)
        
        # Position value = -10 * ask (short position)
        position_value = -10.0 * quote['ask']
        expected_value = portfolio.cash + position_value
        
        value = calculate_portfolio_value(portfolio, market_data, trading_date)
        assert value == pytest.approx(expected_value)


class TestCreateComprehensiveOutput:
    """Test comprehensive output generation."""
    
    @pytest.fixture
    def market_data(self):
        """Create MarketData instance."""
        return MarketData("data/synthetic_options.csv")
    
    @pytest.fixture
    def portfolio(self):
        """Create Portfolio instance."""
        return Portfolio(initial_cash=10_000_000.0)
    
    def test_comprehensive_output_no_positions(self, portfolio, market_data):
        """Test comprehensive output with no positions."""
        trading_date = market_data.dates[0]
        output = create_comprehensive_output(portfolio, market_data, trading_date)
        
        assert len(output) == 0
    
    def test_comprehensive_output_single_position(self, portfolio, market_data):
        """Test comprehensive output with one position."""
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        option_name = options_df.iloc[0]['option_name']
        
        # Open position
        portfolio.update_position(option_name, 10.0, 25.0, 2.5)
        
        # Generate output
        output = create_comprehensive_output(portfolio, market_data, trading_date)
        
        assert len(output) == 1
        record = output[0]
        
        # Check required fields
        assert record['date'] == trading_date
        assert record['option_name'] == option_name
        assert record['units'] == 10.0
        assert 'bid' in record
        assert 'ask' in record
        assert 'mid' in record
        assert 'mtm_price' in record
        assert 'position_value' in record
        assert 'unrealized_pnl' in record
        assert 'transaction_cost' in record
        assert 'expiration' in record
        assert 'strike' in record
        assert 'days_to_expiry' in record
        assert 'underlying_price' in record
        assert 'option_type' in record
    
    def test_comprehensive_output_multiple_positions(self, portfolio, market_data):
        """Test comprehensive output with multiple positions."""
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        option1 = options_df.iloc[0]['option_name']
        option2 = options_df.iloc[1]['option_name']
        
        # Open two positions
        portfolio.update_position(option1, 10.0, 25.0, 2.5)
        portfolio.update_position(option2, 5.0, 30.0, 1.25)
        
        # Generate output
        output = create_comprehensive_output(portfolio, market_data, trading_date)
        
        assert len(output) == 2
        option_names = [r['option_name'] for r in output]
        assert option1 in option_names
        assert option2 in option_names
    
    def test_comprehensive_output_weights(self, portfolio, market_data):
        """Test that position weights sum to ~100%."""
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        option1 = options_df.iloc[0]['option_name']
        option2 = options_df.iloc[1]['option_name']
        
        # Open two positions
        portfolio.update_position(option1, 10.0, 25.0, 2.5)
        portfolio.update_position(option2, 5.0, 30.0, 1.25)
        
        # Generate output
        output = create_comprehensive_output(portfolio, market_data, trading_date)
        
        # Calculate total position value
        total_position_value = sum(r['position_value'] for r in output)
        portfolio_value = calculate_portfolio_value(portfolio, market_data, trading_date)
        
        # Check weights
        for record in output:
            expected_weight = (record['position_value'] / portfolio_value) * 100
            assert record['weight'] == pytest.approx(expected_weight, rel=1e-3)
    
    def test_comprehensive_output_days_to_expiry(self, portfolio, market_data):
        """Test days to expiry calculation."""
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        option_name = options_df.iloc[0]['option_name']
        
        # Open position
        portfolio.update_position(option_name, 10.0, 25.0, 2.5)
        
        # Generate output
        output = create_comprehensive_output(portfolio, market_data, trading_date)
        
        record = output[0]
        metadata = market_data.get_option_metadata(trading_date, option_name)
        
        expected_days = (metadata['expiration'] - trading_date).days
        assert record['days_to_expiry'] == expected_days


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
