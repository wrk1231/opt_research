"""
Tests for settlement module.

Tests option expiration and cash settlement logic.
"""

import pytest
from datetime import date
from opt_research.backtester.settlement import (
    calculate_settlement_value,
    settle_expired_options
)
from opt_research.backtester.portfolio import Portfolio
from opt_research.backtester.market_data import MarketData


class TestCalculateSettlementValue:
    """Test settlement value calculation."""
    
    def test_itm_call(self):
        """Test in-the-money call settlement."""
        value = calculate_settlement_value('call', 1050.0, 1000.0)
        assert value == 50.0
    
    def test_otm_call(self):
        """Test out-of-the-money call settlement."""
        value = calculate_settlement_value('call', 950.0, 1000.0)
        assert value == 0.0
    
    def test_atm_call(self):
        """Test at-the-money call settlement."""
        value = calculate_settlement_value('call', 1000.0, 1000.0)
        assert value == 0.0
    
    def test_itm_put(self):
        """Test in-the-money put settlement."""
        value = calculate_settlement_value('put', 950.0, 1000.0)
        assert value == 50.0
    
    def test_otm_put(self):
        """Test out-of-the-money put settlement."""
        value = calculate_settlement_value('put', 1050.0, 1000.0)
        assert value == 0.0
    
    def test_atm_put(self):
        """Test at-the-money put settlement."""
        value = calculate_settlement_value('put', 1000.0, 1000.0)
        assert value == 0.0
    
    def test_invalid_option_type(self):
        """Test that invalid option type raises error."""
        with pytest.raises(ValueError):
            calculate_settlement_value('invalid', 1000.0, 1000.0)


class TestSettleExpiredOptions:
    """Test option settlement at expiration."""
    
    @pytest.fixture
    def market_data(self):
        """Create MarketData instance."""
        return MarketData("data/synthetic_options.csv")
    
    @pytest.fixture
    def portfolio(self):
        """Create Portfolio instance."""
        return Portfolio(initial_cash=10_000_000.0)
    
    def test_settle_itm_call_long(self, portfolio, market_data):
        """Test settling long ITM call option."""
        # Find an option expiring on the first trading date
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        
        # Find a call option expiring today
        expiring_calls = options_df[
            (options_df['expiration'] == trading_date) & 
            (options_df['option_type'] == 'call')
        ]
        
        if len(expiring_calls) == 0:
            pytest.skip("No expiring calls on first trading date")
        
        option_name = expiring_calls.iloc[0]['option_name']
        strike = expiring_calls.iloc[0]['strike']
        
        # Open long position
        portfolio.update_position(option_name, 10.0, 25.0, 2.5)
        initial_cash = portfolio.cash
        
        # Settle
        settled = settle_expired_options(portfolio, market_data, trading_date)
        
        # Check position removed
        pos = portfolio.get_position(option_name)
        assert pos is None or pos.units == 0.0
        
        # Check cash updated based on intrinsic value
        underlying = market_data.get_underlying_price(trading_date)
        intrinsic = max(0.0, underlying - strike)
        expected_cash = initial_cash + 10.0 * intrinsic
        assert portfolio.cash == pytest.approx(expected_cash)
    
    def test_settle_otm_call_long(self, portfolio, market_data):
        """Test settling long OTM call option (expires worthless)."""
        # This test would need to set up an OTM option at expiration
        # For now, we'll skip if no suitable option exists
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        
        expiring_calls = options_df[
            (options_df['expiration'] == trading_date) & 
            (options_df['option_type'] == 'call')
        ]
        
        if len(expiring_calls) == 0:
            pytest.skip("No expiring calls on first trading date")
        
        # Find an OTM call (strike > underlying)
        underlying = market_data.get_underlying_price(trading_date)
        otm_calls = expiring_calls[expiring_calls['strike'] > underlying]
        
        if len(otm_calls) == 0:
            pytest.skip("No OTM calls available")
        
        option_name = otm_calls.iloc[0]['option_name']
        
        # Open long position
        portfolio.update_position(option_name, 10.0, 5.0, 1.0)
        initial_cash = portfolio.cash
        
        # Settle
        settle_expired_options(portfolio, market_data, trading_date)
        
        # Position should be removed, cash unchanged (OTM)
        pos = portfolio.get_position(option_name)
        assert pos is None or pos.units == 0.0
        assert portfolio.cash == pytest.approx(initial_cash)
    
    def test_settle_short_position(self, portfolio, market_data):
        """Test settling short option position."""
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        
        expiring_options = options_df[options_df['expiration'] == trading_date]
        
        if len(expiring_options) == 0:
            pytest.skip("No expiring options on first trading date")
        
        option_name = expiring_options.iloc[0]['option_name']
        option_type = expiring_options.iloc[0]['option_type']
        strike = expiring_options.iloc[0]['strike']
        
        # Open short position
        portfolio.update_position(option_name, -10.0, 25.0, 2.5)
        initial_cash = portfolio.cash
        
        # Settle
        settle_expired_options(portfolio, market_data, trading_date)
        
        # Position should be removed
        pos = portfolio.get_position(option_name)
        assert pos is None or pos.units == 0.0
        
        # Cash updated (short pays intrinsic value)
        underlying = market_data.get_underlying_price(trading_date)
        if option_type == 'call':
            intrinsic = max(0.0, underlying - strike)
        else:
            intrinsic = max(0.0, strike - underlying)
        
        expected_cash = initial_cash - 10.0 * intrinsic
        assert portfolio.cash == pytest.approx(expected_cash)
    
    def test_settle_multiple_positions(self, portfolio, market_data):
        """Test settling multiple expiring positions."""
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        
        expiring_options = options_df[options_df['expiration'] == trading_date]
        
        if len(expiring_options) < 2:
            pytest.skip("Need at least 2 expiring options")
        
        option1 = expiring_options.iloc[0]['option_name']
        option2 = expiring_options.iloc[1]['option_name']
        
        # Open two positions
        portfolio.update_position(option1, 10.0, 25.0, 2.5)
        portfolio.update_position(option2, 5.0, 30.0, 1.25)
        
        # Settle
        settled = settle_expired_options(portfolio, market_data, trading_date)
        
        # Both positions should be removed
        assert settled == 2
        assert portfolio.get_position(option1) is None or portfolio.get_position(option1).units == 0.0
        assert portfolio.get_position(option2) is None or portfolio.get_position(option2).units == 0.0
    
    def test_no_expiring_options(self, portfolio, market_data):
        """Test when there are no expiring options."""
        # Use a date in the middle of trading days
        trading_date = market_data.dates[10]
        
        # Add a position that doesn't expire today
        options_df = market_data.get_options_on_date(trading_date)
        non_expiring = options_df[options_df['expiration'] != trading_date]
        
        if len(non_expiring) == 0:
            pytest.skip("All options expire on this date")
        
        option_name = non_expiring.iloc[0]['option_name']
        portfolio.update_position(option_name, 10.0, 25.0, 2.5)
        
        initial_cash = portfolio.cash
        
        # Settle
        settled = settle_expired_options(portfolio, market_data, trading_date)
        
        # Nothing should change
        assert settled == 0
        assert portfolio.get_position(option_name).units == 10.0
        assert portfolio.cash == initial_cash


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
