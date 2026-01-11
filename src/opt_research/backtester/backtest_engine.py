"""
Main backtesting engine orchestrator.

Coordinates market data, execution, settlement, and MTM to run an option
backtest over a date range.
"""

from dataclasses import dataclass
from datetime import date
from typing import List, Optional, Tuple, Union
import pandas as pd

from opt_research.backtester.market_data import MarketData
from opt_research.backtester.portfolio import Portfolio
from opt_research.backtester.execution import execute_orders, validate_orders
from opt_research.backtester.settlement import settle_expired_options
from opt_research.backtester.mtm import calculate_portfolio_value, create_comprehensive_output


@dataclass
class BacktestConfig:
    initial_cash: float = 10_000_000.0
    allow_negative_value: bool = True
    allow_borrowing: bool = True
    cash_interest_rate: float = 0.0
    borrow_interest_rate: float = 0.0


class BacktestEngine:
    """Main orchestrator for option backtests."""

    def __init__(self, market_data_path: Union[str, MarketData], config: Optional[BacktestConfig] = None):
        self.config = config or BacktestConfig()
        self.market_data = market_data_path if isinstance(market_data_path, MarketData) else MarketData(market_data_path)
        self.portfolio = Portfolio(initial_cash=self.config.initial_cash)
        self.execution_log: List[dict] = []
        self.settlement_log: List[dict] = []

    def run(
        self,
        orders: pd.DataFrame,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        if 'date' not in orders.columns:
            raise ValueError("Orders must have 'date' column")
        if 'option_name' not in orders.columns or 'target_units' not in orders.columns:
            raise ValueError("Orders must include 'option_name' and 'target_units' columns")

        orders = orders.copy()
        if len(orders) > 0:
            orders['date'] = pd.to_datetime(orders['date']).dt.date
            for _, daily in orders.groupby('date'):
                validate_orders(daily[['option_name', 'target_units']])
        else:
            orders['date'] = pd.to_datetime(orders['date']).dt.date

        trading_dates = self.market_data.get_trading_dates()
        if not trading_dates:
            return pd.DataFrame(), pd.DataFrame()

        if start_date is None:
            start_date = trading_dates[0]
        if end_date is None:
            end_date = trading_dates[-1]

        trading_dates = [d for d in trading_dates if start_date <= d <= end_date]

        comprehensive_rows: List[dict] = []

        for trading_date in trading_dates:
            settlements = settle_expired_options(
                self.portfolio,
                self.market_data,
                trading_date,
                return_reports=True,
            )
            self.settlement_log.extend(settlements)

            daily_orders = orders[orders['date'] == trading_date]
            if not daily_orders.empty:
                exec_reports = execute_orders(
                    self.portfolio,
                    self.market_data,
                    trading_date,
                    daily_orders[['option_name', 'target_units']]
                )
                self.execution_log.extend(exec_reports)

            portfolio_value = calculate_portfolio_value(self.portfolio, self.market_data, trading_date)

            if not self.config.allow_negative_value and portfolio_value < 0:
                raise RuntimeError(f"Portfolio value went negative on {trading_date}: {portfolio_value:.2f}")
            if not self.config.allow_borrowing and self.portfolio.cash < 0:
                raise RuntimeError(f"Cash went negative on {trading_date}: {self.portfolio.cash:.2f}")

            self.portfolio.record_valuation(trading_date, portfolio_value, {})

            comprehensive_rows.extend(create_comprehensive_output(
                self.portfolio,
                self.market_data,
                trading_date
            ))

        simple_output = self.portfolio.get_valuation_history_df()
        if not simple_output.empty:
            simple_output = simple_output.sort_values('date').reset_index(drop=True)

        comprehensive_output = pd.DataFrame(comprehensive_rows)
        if not comprehensive_output.empty:
            comprehensive_output = comprehensive_output.sort_values(['date', 'option_name']).reset_index(drop=True)

        return simple_output, comprehensive_output

    def get_execution_log(self) -> pd.DataFrame:
        return pd.DataFrame(self.execution_log)

    def get_settlement_log(self) -> pd.DataFrame:
        return pd.DataFrame(self.settlement_log)


if __name__ == "__main__":
    print("BacktestEngine smoke test skipped (interactive use only).")
