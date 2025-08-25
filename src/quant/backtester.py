import numpy as np
import pandas as pd
from typing import Dict, List, Optional
from dataclasses import dataclass
from .strategies import BaseStrategy

@dataclass
class BacktestResults:
    """Container for backtest results"""
    returns: np.ndarray
    cumulative_returns: np.ndarray
    total_return: float
    annual_return: float
    volatility: float
    sharpe_ratio: float
    sortino_ratio: float
    
    max_drawdown: float
    var_95: float
    cvar_95: float
    
    win_rate: float
    profit_factor: float
    total_trades: int
    
    final_portfolio_value: float
    signals: np.ndarray

class Backtester:
    """Backtesting engine with transaction costs"""
    
    def __init__(self, initial_capital: float = 100000, transaction_cost: float = 0.001):
        self.initial_capital = initial_capital
        self.transaction_cost = transaction_cost
        
    def run_backtest(self, strategy: BaseStrategy, price_data: PriceData) -> BacktestResults:
        signals = strategy.generate_signals(price_data)
        positions = self._calculate_positions(signals)
        position_changes = np.diff(positions, prepend=0)

        returns = self._calculate_returns(
            prices=price_data.close,
            positions=positions,
            position_changes=position_changes
        )

        cumulative_returns = np.cumprod(1 + returns)

        results = BacktestResults(
            returns=returns,
            cumulative_returns=cumulative_returns,
            total_return=cumulative_returns[-1] - 1,
            annual_return=np.mean(returns) * 252,
            volatility=np.std(returns) * np.sqrt(252),
            sharpe_ratio=self.calculate_sharpe_ratio(returns),
            sortino_ratio=self.calculate_sharpe_ratio(returns[returns < 0]),
            max_drawdown=self.calculate_max_drawdown(cumulative_returns),
            var_95=np.percentile(returns, 5),
            cvar_95=np.mean(returns[returns <= np.percentile(returns, 5)]),
            win_rate=self.calculate_win_rate(returns),
            profit_factor=self.calculate_profit_factor(returns),
            total_trades=len(signals[signals != 0]),
            final_portfolio_value=self.initial_capital * cumulative_returns[-1],
            signals=signals
        )

        return results
        
    def calculate_sharpe_ratio(self, returns: np.ndarray, periods_per_year: int = 252) -> float:
        if len(returns) == 0 or returns.std() == 0:
            return 0.0

        mean_return = returns.mean()
        annualized_return = mean_return * periods_per_year

        annualized_volatility = returns.std() * np.sqrt(periods_per_year)

        if annualized_volatility == 0:
            return 0.0
        
        return annualized_return / annualized_volatility
        
        
    def calculate_max_drawdown(self, cumulative_returns: np.ndarray) -> float:
        portfolio_value = self.initial_capital * cumulative_returns

        running_max = np.maximum.accumulate(portfolio_value)

        drawdowns = (portfolio_value - running_max) / running_max

        return drawdowns.min()


        
    def calculate_win_rate(self, returns: np.ndarray) -> float:
        trading_returns = returns[returns != 0]

        if len(trading_returns) == 0:
            return 0.0
        
        return np.sum(trading_returns > 0) / len(trading_returns)
        
    def calculate_profit_factor(self, returns: np.ndarray) -> float:
        profits = returns[returns > 0].sum()
        losses = abs(returns[returns < 0].sum())

        if losses == 0:
            if profits > 0:
                return float('inf')
            else:
                return 0.0
        
        return profits / losses
    
    def calculate_total_return(self, cumulative_returns: np.ndarray) -> float:
        if len(cumulative_returns) == 0:
            return 0.0
        return cumulative_returns[-1] - 1