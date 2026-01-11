"""
Market data loader and option metadata management.

This module loads option chain data from CSV and provides lookup functionality
for option prices, metadata, and underlying prices.
"""

import pandas as pd
from datetime import datetime, date
from typing import Dict, Optional, Tuple
import os


def parse_option_name(option_name: str) -> Dict[str, any]:
    """
    Parse option name to extract expiration date and strike price.
    
    Args:
        option_name: Option name in format 'C_YYYYMMDD_KKKK' or 'P_YYYYMMDD_KKKK'
        
    Returns:
        Dictionary with 'expiration' (date) and 'strike' (int) keys
        
    Example:
        >>> parse_option_name('C_20260107_1000')
        {'expiration': date(2026, 1, 7), 'strike': 1000}
    """
    parts = option_name.split('_')
    if len(parts) != 3:
        raise ValueError(f"Invalid option name format: {option_name}")
    
    expiration = datetime.strptime(parts[1], '%Y%m%d').date()
    strike = int(parts[2])
    
    return {'expiration': expiration, 'strike': strike}


class MarketData:
    """
    Market data loader and provider for option backtesting.
    
    Loads synthetic option data from CSV and provides efficient lookup
    of option prices, metadata, and underlying prices by date.
    
    Attributes:
        data: Full DataFrame of option data
        dates: Sorted list of unique trading dates
        _data_by_date: Dictionary mapping dates to filtered DataFrames
    """
    
    def __init__(self, csv_path: str):
        """
        Initialize market data loader.
        
        Args:
            csv_path: Path to synthetic_options.csv file
            
        Raises:
            FileNotFoundError: If CSV file does not exist
            ValueError: If CSV has invalid structure
        """
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"Market data file not found: {csv_path}")
        
        # Load CSV
        self.data = pd.read_csv(csv_path)
        
        # Validate required columns
        required_cols = [
            'date', 'option_name', 'option_type', 'bid', 'ask', 'mid',
            'expiration', 'strike', 'underlying', 'moneyness',
            'implied_volatility', 'delta'
        ]
        missing = set(required_cols) - set(self.data.columns)
        if missing:
            raise ValueError(f"Missing required columns: {missing}")
        
        # Convert date columns to datetime
        self.data['date'] = pd.to_datetime(self.data['date']).dt.date
        self.data['expiration'] = pd.to_datetime(self.data['expiration']).dt.date
        
        # Get sorted unique dates
        self.dates = sorted(self.data['date'].unique())
        
        # Create date-indexed lookup for efficiency
        self._data_by_date: Dict[date, pd.DataFrame] = {}
        for trading_date in self.dates:
            self._data_by_date[trading_date] = self.data[
                self.data['date'] == trading_date
            ].copy()
    
    def get_trading_dates(self) -> list:
        """
        Get list of all trading dates in chronological order.
        
        Returns:
            List of date objects
        """
        return self.dates.copy()
    
    def get_options_on_date(self, trading_date: date) -> pd.DataFrame:
        """
        Get all option data for a specific trading date.
        
        Args:
            trading_date: The trading date to query
            
        Returns:
            DataFrame with all options available on that date
            
        Raises:
            KeyError: If date not found in market data
        """
        if trading_date not in self._data_by_date:
            raise KeyError(f"No market data for date: {trading_date}")
        
        return self._data_by_date[trading_date].copy()
    
    def get_option_quote(
        self, trading_date: date, option_name: str
    ) -> Optional[Dict[str, any]]:
        """
        Get bid/ask quote for a specific option on a specific date.
        
        Args:
            trading_date: The trading date
            option_name: The option identifier (e.g., 'C_20260107_1000')
            
        Returns:
            Dictionary with 'bid', 'ask', 'mid', 'option_type', 'expiration', 
            'strike', 'underlying' keys, or None if not found
        """
        if trading_date not in self._data_by_date:
            return None
        
        df = self._data_by_date[trading_date]
        match = df[df['option_name'] == option_name]
        
        if match.empty:
            return None
        
        row = match.iloc[0]
        return {
            'bid': float(row['bid']),
            'ask': float(row['ask']),
            'mid': float(row['mid']),
            'option_type': str(row['option_type']),
            'expiration': row['expiration'],
            'strike': float(row['strike']),
            'underlying': float(row['underlying']),
            'implied_volatility': float(row['implied_volatility']),
            'delta': float(row['delta']),
        }

    def get_option_metadata(
        self, trading_date: date, option_name: str
    ) -> Optional[Dict[str, any]]:
        """Return option metadata for tests (option_type, expiration, strike, underlying)."""
        quote = self.get_option_quote(trading_date, option_name)
        if quote is None:
            return None
        return {
            'option_type': quote['option_type'],
            'expiration': quote['expiration'],
            'strike': quote['strike'],
            'underlying': quote['underlying'],
            'underlying_price': quote['underlying'],
        }
    
    def get_underlying_price(self, trading_date: date) -> Optional[float]:
        """
        Get underlying asset price for a specific date.
        
        Args:
            trading_date: The trading date
            
        Returns:
            Underlying price as float, or None if date not found
        """
        if trading_date not in self._data_by_date:
            return None
        
        # All options on same date have same underlying price
        return float(self._data_by_date[trading_date]['underlying'].iloc[0])
    
    def get_options_expiring_on(
        self, trading_date: date, expiration_date: date
    ) -> pd.DataFrame:
        """
        Get all options that expire on a specific date, as of a trading date.
        
        Args:
            trading_date: The current trading date
            expiration_date: The expiration date to filter by
            
        Returns:
            DataFrame with options expiring on expiration_date
        """
        if trading_date not in self._data_by_date:
            return pd.DataFrame()
        
        df = self._data_by_date[trading_date]
        return df[df['expiration'] == expiration_date].copy()


if __name__ == "__main__":
    """Smoke test for MarketData module."""
    print("Testing MarketData module...")
    
    # Test option name parsing
    parsed = parse_option_name('C_20260107_1000')
    assert parsed['expiration'] == date(2026, 1, 7)
    assert parsed['strike'] == 1000
    print("✓ parse_option_name works")
    
    # Test MarketData loading
    csv_path = "data/synthetic_options.csv"
    if os.path.exists(csv_path):
        md = MarketData(csv_path)
        print(f"✓ Loaded {len(md.data)} options")
        print(f"✓ Trading dates: {len(md.dates)} days from {md.dates[0]} to {md.dates[-1]}")
        
        # Test getting options on a date
        first_date = md.dates[0]
        options = md.get_options_on_date(first_date)
        print(f"✓ Found {len(options)} options on {first_date}")
        
        # Test getting a quote
        sample_option = options['option_name'].iloc[0]
        quote = md.get_option_quote(first_date, sample_option)
        if quote:
            print(f"✓ Quote for {sample_option}: bid={quote['bid']:.2f}, ask={quote['ask']:.2f}")
        
        # Test getting underlying price
        underlying = md.get_underlying_price(first_date)
        print(f"✓ Underlying price on {first_date}: {underlying:.2f}")
        
        print("\n✅ All MarketData tests passed!")
    else:
        print(f"⚠ CSV file not found at {csv_path} - skipping integration test")
        print("✅ Basic tests passed!")
