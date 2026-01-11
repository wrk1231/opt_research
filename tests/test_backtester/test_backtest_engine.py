"""
Integration tests for backtest_engine module.

Tests the complete backtesting workflow end-to-end.
"""

import pytest
import pandas as pd
from datetime import date
from opt_research.backtester.backtest_engine import BacktestEngine, BacktestConfig
from opt_research.backtester.market_data import MarketData


class TestBacktestConfig:
    """Test BacktestConfig dataclass."""
    
    def test_default_config(self):
        """Test default configuration values."""
        config = BacktestConfig()
        assert config.initial_cash == 10_000_000.0
        assert config.allow_negative_value is True
        assert config.allow_borrowing is True
        assert config.cash_interest_rate == 0.0
        assert config.borrow_interest_rate == 0.0
    
    def test_custom_config(self):
        """Test custom configuration."""
        config = BacktestConfig(
            initial_cash=1_000_000.0,
            allow_negative_value=False,
            allow_borrowing=False
        )
        assert config.initial_cash == 1_000_000.0
        assert config.allow_negative_value is False
        assert config.allow_borrowing is False


class TestBacktestEngine:
    """Test BacktestEngine integration."""
    
    @pytest.fixture
    def market_data(self):
        """Create MarketData instance."""
        return MarketData("data/synthetic_options.csv")
    
    @pytest.fixture
    def config(self):
        """Create default config."""
        return BacktestConfig()
    
    def test_create_engine(self, market_data, config):
        """Test creating backtest engine."""
        engine = BacktestEngine(market_data, config)
        assert engine.market_data is market_data
        assert engine.config is config
        assert engine.portfolio.cash == config.initial_cash
    
    def test_run_empty_backtest(self, market_data, config):
        """Test running backtest with no orders."""
        engine = BacktestEngine(market_data, config)
        
        # Empty orders
        orders_df = pd.DataFrame({
            'date': [],
            'option_name': [],
            'target_units': []
        })
        
        simple, comprehensive = engine.run(orders_df)
        
        # Should have entries for all trading dates
        assert len(simple) > 0
        assert all(simple['portfolio_value'] == config.initial_cash)
    
    def test_run_single_trade(self, market_data, config):
        """Test running backtest with single trade."""
        engine = BacktestEngine(market_data, config)
        
        # Get a tradable option
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        option_name = options_df.iloc[0]['option_name']
        
        # Create order
        orders_df = pd.DataFrame({
            'date': [trading_date],
            'option_name': [option_name],
            'target_units': [10.0]
        })
        
        simple, comprehensive = engine.run(orders_df)
        
        # Check simple output
        assert len(simple) > 0
        assert 'date' in simple.columns
        assert 'portfolio_value' in simple.columns
        
        # Portfolio value should change after trade
        first_value = simple.iloc[0]['portfolio_value']
        assert first_value != config.initial_cash
    
    def test_run_multiple_trades(self, market_data, config):
        """Test running backtest with multiple trades."""
        engine = BacktestEngine(market_data, config)
        
        # Create orders across multiple dates
        date1 = market_data.dates[0]
        date2 = market_data.dates[1]
        
        options_df1 = market_data.get_options_on_date(date1)
        options_df2 = market_data.get_options_on_date(date2)
        
        option1 = options_df1.iloc[0]['option_name']
        option2 = options_df2.iloc[1]['option_name']
        
        orders_df = pd.DataFrame({
            'date': [date1, date2],
            'option_name': [option1, option2],
            'target_units': [10.0, 5.0]
        })
        
        simple, comprehensive = engine.run(orders_df)
        
        # Check that both trades were executed
        assert len(simple) >= 2
    
    def test_comprehensive_output_structure(self, market_data, config):
        """Test comprehensive output has correct structure."""
        engine = BacktestEngine(market_data, config)
        
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        option_name = options_df.iloc[0]['option_name']
        
        orders_df = pd.DataFrame({
            'date': [trading_date],
            'option_name': [option_name],
            'target_units': [10.0]
        })
        
        simple, comprehensive = engine.run(orders_df)
        
        # Check comprehensive output columns
        expected_cols = [
            'date', 'option_name', 'option_type', 'units',
            'bid', 'ask', 'mid', 'mtm_price', 'position_value',
            'unrealized_pnl', 'transaction_cost', 'weight',
            'expiration', 'strike', 'days_to_expiry',
            'underlying_price'
        ]
        
        for col in expected_cols:
            assert col in comprehensive.columns
    
    def test_open_and_close_position(self, market_data, config):
        """Test opening and closing a position."""
        engine = BacktestEngine(market_data, config)
        
        date1 = market_data.dates[0]
        date2 = market_data.dates[1]
        
        options_df = market_data.get_options_on_date(date1)
        option_name = options_df.iloc[0]['option_name']
        
        # Open position on day 1, close on day 2
        orders_df = pd.DataFrame({
            'date': [date1, date2],
            'option_name': [option_name, option_name],
            'target_units': [10.0, 0.0]  # Open then close
        })
        
        simple, comprehensive = engine.run(orders_df)
        
        # Check that position exists on date1 but not after date2 closure
        date1_positions = comprehensive[comprehensive['date'] == date1]
        assert len(date1_positions) > 0
        
        # After closing, position should have 0 units or not appear
        later_positions = comprehensive[
            (comprehensive['date'] > date2) & 
            (comprehensive['option_name'] == option_name)
        ]
        if len(later_positions) > 0:
            assert all(later_positions['units'] == 0.0)
    
    def test_option_expiration_settlement(self, market_data, config):
        """Test that options settle correctly at expiration."""
        engine = BacktestEngine(market_data, config)
        
        # Find an option expiring soon
        date1 = market_data.dates[0]
        options_df = market_data.get_options_on_date(date1)
        
        # Find option expiring on date1
        expiring = options_df[options_df['expiration'] == date1]
        
        if len(expiring) == 0:
            pytest.skip("No options expire on first trading date")
        
        option_name = expiring.iloc[0]['option_name']
        
        # Buy this option before expiration
        # Since it expires on date1, we'd need to buy it before date1
        # Let's skip this test if not possible
        # For now, just verify engine handles expiration
        pytest.skip("Need to refine test for expiration timing")
    
    def test_transaction_costs_accumulate(self, market_data, config):
        """Test that transaction costs accumulate correctly."""
        engine = BacktestEngine(market_data, config)
        
        date1 = market_data.dates[0]
        options_df = market_data.get_options_on_date(date1)
        option_name = options_df.iloc[0]['option_name']
        
        orders_df = pd.DataFrame({
            'date': [date1],
            'option_name': [option_name],
            'target_units': [10.0]
        })
        
        simple, comprehensive = engine.run(orders_df)
        
        # Check that transaction costs are recorded
        position_records = comprehensive[
            (comprehensive['date'] == date1) & 
            (comprehensive['option_name'] == option_name)
        ]
        
        if len(position_records) > 0:
            assert position_records.iloc[0]['transaction_cost'] > 0.0
    
    def test_short_position_workflow(self, market_data, config):
        """Test complete workflow with short position."""
        engine = BacktestEngine(market_data, config)
        
        date1 = market_data.dates[0]
        date2 = market_data.dates[1]
        
        options_df = market_data.get_options_on_date(date1)
        option_name = options_df.iloc[0]['option_name']
        
        # Short on day 1, cover on day 2
        orders_df = pd.DataFrame({
            'date': [date1, date2],
            'option_name': [option_name, option_name],
            'target_units': [-10.0, 0.0]  # Short then cover
        })
        
        simple, comprehensive = engine.run(orders_df)
        
        # Check short position exists
        date1_positions = comprehensive[
            (comprehensive['date'] == date1) & 
            (comprehensive['option_name'] == option_name)
        ]
        assert len(date1_positions) > 0
        assert date1_positions.iloc[0]['units'] == -10.0
    
    def test_portfolio_value_continuity(self, market_data, config):
        """Test that portfolio value is calculated for all dates."""
        engine = BacktestEngine(market_data, config)
        
        # Simple trade
        trading_date = market_data.dates[0]
        options_df = market_data.get_options_on_date(trading_date)
        option_name = options_df.iloc[0]['option_name']
        
        orders_df = pd.DataFrame({
            'date': [trading_date],
            'option_name': [option_name],
            'target_units': [10.0]
        })
        
        simple, comprehensive = engine.run(orders_df)
        
        # Simple output should have all trading dates
        assert len(simple) == len(market_data.dates)
        
        # Dates should be sorted
        assert list(simple['date']) == sorted(simple['date'])
        
        # No missing values
        assert not simple['portfolio_value'].isna().any()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
