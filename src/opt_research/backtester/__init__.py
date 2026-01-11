"""
Backtester module for options trading simulation.

This module provides a mark-to-market backtesting engine for European options.
It handles trade execution, portfolio management, option settlement, and valuation.
"""

from opt_research.backtester.market_data import MarketData
from opt_research.backtester.portfolio import Portfolio
from opt_research.backtester.backtest_engine import BacktestEngine, BacktestConfig

__all__ = [
    "BacktestEngine",
    "BacktestConfig",
    "MarketData",
    "Portfolio",
]
