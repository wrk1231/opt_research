"""
Tests for market_data module.

Tests option parsing, data loading, and market data lookup functionality.
"""

import pytest
import pandas as pd
from datetime import date
from opt_research.backtester.market_data import (
    parse_option_name,
    MarketData
)


class TestParseOptionName:
    """Test option name parsing."""
    
    def test_parse_call_option(self):
        """Test parsing a call option name."""
        result = parse_option_name('C_20260107_1000')
        assert result['expiration'] == date(2026, 1, 7)
        assert result['strike'] == 1000
    
    def test_parse_put_option(self):
        """Test parsing a put option name."""
        result = parse_option_name('P_20260115_0950')
        assert result['expiration'] == date(2026, 1, 15)
        assert result['strike'] == 950
    
    def test_parse_different_strike(self):
        """Test parsing with different strike prices."""
        result = parse_option_name('C_20260120_1050')
        assert result['expiration'] == date(2026, 1, 20)
        assert result['strike'] == 1050
    
    def test_invalid_format_raises_error(self):
        """Test that invalid format raises ValueError."""
        with pytest.raises(ValueError):
            parse_option_name('INVALID_NAME')
    
    def test_invalid_date_raises_error(self):
        """Test that invalid date raises ValueError."""
        with pytest.raises(ValueError):
            parse_option_name('C_20261399_1000')


class TestMarketData:
    """Test MarketData class."""
    
    @pytest.fixture
    def market_data(self):
        """Create MarketData instance from synthetic data."""
        return MarketData("data/synthetic_options.csv")
    
    def test_load_data(self, market_data):
        """Test that data loads successfully."""
        assert len(market_data.data) > 0
        assert 'date' in market_data.data.columns
        assert 'option_name' in market_data.data.columns
        assert 'bid' in market_data.data.columns
        assert 'ask' in market_data.data.columns
    
    def test_dates_sorted(self, market_data):
        """Test that trading dates are sorted."""
        dates = market_data.dates
        assert dates == sorted(dates)
    
    def test_get_trading_dates(self, market_data):
        """Test getting list of trading dates."""
        dates = market_data.get_trading_dates()
        assert len(dates) > 0
        assert all(isinstance(d, date) for d in dates)
    
    def test_get_options_on_date(self, market_data):
        """Test getting options for a specific date."""
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        assert len(options_df) > 0
        assert all(options_df['date'] == trading_date)
    
    def test_get_option_quote(self, market_data):
        """Test getting a quote for a specific option."""
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        option_name = options_df.iloc[0]['option_name']
        
        quote = market_data.get_option_quote(trading_date, option_name)
        assert 'bid' in quote
        assert 'ask' in quote
        assert 'mid' in quote
        assert quote['ask'] >= quote['bid']
        assert quote['mid'] == (quote['bid'] + quote['ask']) / 2
    
    def test_get_option_metadata(self, market_data):
        """Test getting option metadata."""
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        option_name = options_df.iloc[0]['option_name']
        
        metadata = market_data.get_option_metadata(trading_date, option_name)
        assert 'option_type' in metadata
        assert 'expiration' in metadata
        assert 'strike' in metadata
        assert 'underlying' in metadata
        assert metadata['option_type'] in ['call', 'put']
    
    def test_get_underlying_price(self, market_data):
        """Test getting underlying price for a date."""
        trading_date = market_data.dates[0]
        price = market_data.get_underlying_price(trading_date)
        assert price > 0
    
    def test_option_not_found_returns_none(self, market_data):
        """Test that non-existent option returns None."""
        trading_date = market_data.dates[0]
        quote = market_data.get_option_quote(trading_date, 'NONEXISTENT')
        assert quote is None
        
        metadata = market_data.get_option_metadata(trading_date, 'NONEXISTENT')
        assert metadata is None
    
    def test_data_consistency(self, market_data):
        """Test that bid <= mid <= ask for all options."""
        for trading_date in market_data.dates[:5]:  # Test first 5 days
            options_df = market_data.get_options_on_date(trading_date)
            assert all(options_df['bid'] <= options_df['mid'])
            assert all(options_df['mid'] <= options_df['ask'])


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
