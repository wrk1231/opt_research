"""
opt_research: Synthetic option data generation with arbitrage-free guarantees.

This package provides tools for generating realistic synthetic option market data
using SVI (Stochastic Volatility Inspired) volatility surface parameterization
with guaranteed absence of static arbitrage opportunities.

It also includes a mark-to-market backtesting engine for European options.
"""

__version__ = "0.1.0"

# Import backtester components
from opt_research.backtester import (
    BacktestEngine,
    BacktestConfig,
    Portfolio,
    MarketData,
)

__all__ = [
    "BacktestEngine",
    "BacktestConfig",
    "Portfolio",
    "MarketData",
]
