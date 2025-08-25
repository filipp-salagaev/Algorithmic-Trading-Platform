import numpy as np
import pandas as pd
from abc import ABC, abstractmethod
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from .indicators import sma, ema, rsi, macd, bollinger_bands, PriceData

class BaseStrategy(ABC):
    """All strategies inherit from this"""
    
    @abstractmethod
    def generate_signals(self, price_data: PriceData) -> np.ndarray:
        """Must return array of signals: 1, 0, or -1"""
        pass

class MovingAverageCrossover(BaseStrategy):
    def __init__(self, fast_period: int = 10, slow_period: int = 20):
        self.fast_period = fast_period
        self.slow_period = slow_period
    
    def generate_signals(self, price_data: PriceData) -> np.ndarray:
        fast_ma = sma(pd.Series(price_data.close), self.fast_period)
        slow_ma = sma(pd.Series(price_data.close), self.slow_period)
        
        signals = np.zeros(len(price_data.close))
        
        for i in range(1, len(signals)):
            if fast_ma.iloc[i] > slow_ma.iloc[i] and fast_ma.iloc[i-1] <= slow_ma.iloc[i-1]:
                signals[i] = 1
            elif fast_ma.iloc[i] < slow_ma.iloc[i] and fast_ma.iloc[i-1] >= slow_ma.iloc[i-1]:
                signals[i] = -1
                
        return signals

class BollingerBandsStrategy(BaseStrategy):
    def __init__(self, period: int = 20, std_dev: float = 2.0):
        self.period = period
        self.std_dev = std_dev
    
    def generate_signals(self, price_data: PriceData) -> np.ndarray:
        prices = pd.Series(price_data.close)
        
        bb = bollinger_bands(prices, self.period, self.std_dev)
        upper_band = bb['upper_band']
        lower_band = bb['lower_band']
        
        signals = np.zeros(len(prices))
        
        for i in range(len(signals)):
            if pd.notna(upper_band.iloc[i]) and pd.notna(lower_band.iloc[i]):
                if prices.iloc[i] > upper_band.iloc[i]:
                    signals[i] = -1
                elif prices.iloc[i] < lower_band.iloc[i]:
                    signals[i] = 1
                    
        return signals

class MomentumStrategy(BaseStrategy):
    def __init__(self, lookback_period: int = 20, entry_threshold: float = 0.02):
        """
        Args:
            lookback_period: How far back to measure momentum
            entry_threshold: Minimum momentum to trigger signal (0.02 = 2%)
        """
        self.lookback_period = lookback_period
        self.entry_threshold = entry_threshold
    
    def generate_signals(self, price_data: PriceData) -> np.ndarray:
        prices = pd.Series(price_data.close)
        signals = np.zeros(len(prices))
        
        for i in range(self.lookback_period, len(prices)):
            current_price = prices.iloc[i]
            lookback_price = prices.iloc[i - self.lookback_period]
            
            momentum = (current_price - lookback_price) / lookback_price
            
            if momentum > self.entry_threshold:
                signals[i] = 1
            elif momentum < -self.entry_threshold:
                signals[i] = -1
                
        return signals

class RSIMeanReversion(BaseStrategy):
    def __init__(self, rsi_period: int = 14, oversold: float = 30, overbought: float = 70):
        """
        Args:
            rsi_period: Period for RSI calculation
            oversold: RSI level to trigger buy (typically 30)
            overbought: RSI level to trigger sell (typically 70)
        """
        self.rsi_period = rsi_period
        self.oversold = oversold
        self.overbought = overbought
    
    def generate_signals(self, price_data: PriceData) -> np.ndarray:
        prices = pd.Series(price_data.close)
        rsi_values = rsi(prices, self.rsi_period)
        
        signals = np.zeros(len(prices))
        
        for i in range(len(signals)):
            if pd.notna(rsi_values.iloc[i]):
                if rsi_values.iloc[i] < self.oversold:
                    signals[i] = 1   # Buy signal
                elif rsi_values.iloc[i] > self.overbought:
                    signals[i] = -1  # Sell signal
                    
        return signals