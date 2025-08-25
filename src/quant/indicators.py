import numpy as np
import pandas as pd
from typing import List, Dict, Union, Optional
from dataclasses import dataclass
from datetime import datetime

@dataclass
class PriceData:
    timestamps: List[datetime]
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray  
    close: np.ndarray
    volume: np.ndarray

    
def sma(prices: Union[pd.Series, np.ndarray], period: int) -> pd.Series:
    if not isinstance(prices, pd.Series):
        prices = pd.Series(prices)
    return prices.rolling(window=period).mean()

def ema(prices : Union[pd.Series, np.ndarray], period : int) -> pd.Series:
    if not isinstance(prices, pd.Series):
        prices = pd.Series(prices)
    return prices.ewm(span=period, adjust=False).mean()

def rsi(prices : Union[pd.Series, np.ndarray], period: int) -> pd.Series:
    if not isinstance(prices, pd.Series):
        prices = pd.Series(prices)
    
    deltas = prices.diff()
    
    gains = deltas.where(deltas > 0, 0)
    losses = -deltas.where(deltas < 0, 0)
    
    avg_gain = gains.ewm(alpha=1/period, adjust=False).mean()
    avg_loss = losses.ewm(alpha=1/period, adjust=False).mean()
    
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    
    rsi = rsi.fillna(100)
    
    return rsi

def macd(prices : Union[pd.Series, np.ndarray]) -> Dict[str, pd.Series]:
    if not isinstance(prices, pd.Series):
        prices = pd.Series(prices)
    short_ema = ema(prices, 12)
    long_ema = ema(prices, 26)
    macd_line = short_ema - long_ema
    signal_line = ema(macd_line, 9)
    histogram = macd_line - signal_line
    return {
        "macd_line": macd_line,
        "signal_line": signal_line,
        "histogram": histogram
    }

def bollinger_bands(prices : Union[pd.Series, np.ndarray], period : int, std_dev : float = 2.0) -> Dict[pd.Series]:
    if not isinstance(prices, pd.Series):
        prices = pd.Series(prices)
    middle_band = sma(prices, period)
    std = prices.rolling(window=period).std()
    upper_band = middle_band + (std_dev * std)
    lower_band = middle_band - (std_dev * std)
    return {
        "upper_band": upper_band,
        "middle_band": middle_band,
        "lower_band": lower_band
    }
