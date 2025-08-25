from fastapi import APIRouter, HTTPException, Query
from typing import List, Dict, Optional, Tuple, Union
from datetime import datetime
from pydantic import BaseModel
import pandas as pd
import numpy as np

from ...quant.backtester import Backtester, BacktestResults
from ...quant.strategies import (
    BaseStrategy,
    BollingerBandsStrategy,
    MovingAverageCrossover,
    MomentumStrategy,
    RSIMeanReversion
)
from ...quant.indicators import (
    sma, ema, rsi, macd, bollinger_bands, PriceData
)
from ...core.data_manager import DataManager

from typing import Any
import joblib
import os

from ...quant.ml_models import XGBoostPredictor, MLPredictor
from ...quant.portfolio import Portfolio, PortfolioOptimizer

router = APIRouter(prefix="/quant", tags=["quantitative"])

class BacktestRequest(BaseModel):
    symbol: str
    strategy: str
    period: str = "1y"
    parameters: Dict[str, Union[int, float]] = {}

class BacktestResponse(BaseModel):
    total_return: float
    annual_return: float
    sharpe_ratio: float
    max_drawdown: float
    win_rate: float
    total_trades: int
    symbol: str
    strategy: str
    period: str
    initial_capital: float
    final_value: float
    
class IndicatorDataPoint(BaseModel):
    timestamp: str
    close: float
    indicators: Dict[str, Optional[float]]

class IndicatorResponse(BaseModel):
    symbol: str
    period: str
    data: List[IndicatorDataPoint]

def convert_to_price_data(historical_data: List[Dict]) -> PriceData:
    """Convert historical data from data_manager to PriceData format"""
    timestamps = [datetime.fromisoformat(d['timestamp'].replace('Z', '+00:00')) for d in historical_data]
    opens = np.array([d['open'] for d in historical_data])
    highs = np.array([d['high'] for d in historical_data])
    lows = np.array([d['low'] for d in historical_data])
    closes = np.array([d['close'] for d in historical_data])
    volumes = np.array([d['volume'] for d in historical_data])
    
    return PriceData(
        timestamps=timestamps,
        open=opens,
        high=highs,
        low=lows,
        close=closes,
        volume=volumes
    )

def create_strategy(strategy_name: str, parameters: Dict) -> BaseStrategy:
    """Create strategy instance from string name"""
    if strategy_name == "moving_average":
        return MovingAverageCrossover(
            fast_period=int(parameters.get("fast_period", 10)),
            slow_period=int(parameters.get("slow_period", 20))
        )
    elif strategy_name == "bollinger_bands":  # Add this!
        return BollingerBandsStrategy(
            period=int(parameters.get("period", 20)),
            std_dev=float(parameters.get("std_dev", 2.0))
        )
    elif strategy_name == "momentum":
        return MomentumStrategy(
            period=int(parameters.get("period", 14))
        )
    elif strategy_name == "rsi_reversion":
        return RSIMeanReversion(
            period=int(parameters.get("period", 14)),
            oversold=float(parameters.get("oversold", 30)),
            overbought=float(parameters.get("overbought", 70))
        )
    else:
        raise ValueError(f"Unknown strategy: {strategy_name}")
    
def parse_indicator_string(indicator: str) -> Tuple[str, Dict]:
    """Parse indicator string like 'sma_20' into function and params"""
    parts = indicator.split("_")
    name = parts[0]
    params = {}
    
    if name in ["sma", "ema", "rsi"] and len(parts) > 1:
        params["period"] = int(parts[1])
    elif name == "bollinger" and len(parts) >= 2:
        params["period"] = int(parts[1])
        if len(parts) > 2:
            params["std_dev"] = float(parts[2])
    
    return name, params

@router.post("/backtest", response_model=BacktestResponse)
async def run_backtest(request: BacktestRequest):
    """Run a backtest with specified strategy"""
    try:
        data_manager = DataManager()
        
        historical_data = await data_manager.get_historical_data(request.symbol, request.period)
        
        if not historical_data:
            raise HTTPException(status_code=404, detail=f"No historical data found for {request.symbol}")
        
        price_data = convert_to_price_data(historical_data)
        
        strategy = create_strategy(request.strategy, request.parameters)
        
        backtester = Backtester(initial_capital=100000, transaction_cost=0.001)
        results = backtester.run_backtest(strategy, price_data)
        
        # Return response
        return BacktestResponse(
            total_return=results.total_return,
            annual_return=results.annual_return,
            sharpe_ratio=results.sharpe_ratio,
            max_drawdown=results.max_drawdown,
            win_rate=results.win_rate,
            total_trades=results.total_trades,
            symbol=request.symbol,
            strategy=request.strategy,
            period=request.period,
            initial_capital=backtester.initial_capital,
            final_value=results.final_portfolio_value
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Backtest failed: {str(e)}")

@router.get("/indicators/{symbol}", response_model=IndicatorResponse)
async def get_indicators(
    symbol: str,
    indicators: List[str] = Query(..., description="List of indicators like sma_20, rsi_14"),
    period: str = Query("1mo", description="Time period")
):
    """Calculate technical indicators for a symbol"""
    try:
        data_manager = DataManager()
        historical_data = await data_manager.get_historical_data(symbol, period)
        
        if not historical_data:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")
        
        price_data = convert_to_price_data(historical_data)
        close_prices = pd.Series(price_data.close)
        
        data_points = []
        for i in range(len(price_data.close)):
            data_points.append({
                "timestamp": price_data.timestamps[i].isoformat(),
                "close": float(price_data.close[i]),
                "indicators": {}
            })
        
        for indicator_str in indicators:
            name, params = parse_indicator_string(indicator_str)
            
            if name == "sma":
                values = sma(close_prices, **params)
            elif name == "ema":
                values = ema(close_prices, **params)
            elif name == "rsi":
                values = rsi(close_prices, **params)
            elif name == "macd":
                macd_result = macd(close_prices)
                for i, (macd_val, signal_val, hist_val) in enumerate(zip(
                    macd_result['macd_line'],
                    macd_result['signal_line'],
                    macd_result['histogram']
                )):
                    data_points[i]["indicators"]["macd"] = float(macd_val) if not pd.isna(macd_val) else None
                    data_points[i]["indicators"]["macd_signal"] = float(signal_val) if not pd.isna(signal_val) else None
                    data_points[i]["indicators"]["macd_histogram"] = float(hist_val) if not pd.isna(hist_val) else None
                continue
            elif name == "bollinger":
                bb_result = bollinger_bands(close_prices, **params)
                for i, (upper, middle, lower) in enumerate(zip(
                    bb_result['upper_band'],
                    bb_result['middle_band'],
                    bb_result['lower_band']
                )):
                    data_points[i]["indicators"]["bb_upper"] = float(upper) if not pd.isna(upper) else None
                    data_points[i]["indicators"]["bb_middle"] = float(middle) if not pd.isna(middle) else None
                    data_points[i]["indicators"]["bb_lower"] = float(lower) if not pd.isna(lower) else None
                continue
            else:
                raise ValueError(f"Unknown indicator: {name}")
            
            for i, value in enumerate(values):
                data_points[i]["indicators"][f"{name}_{params.get('period', '')}"[:-1] if params.get('period') else name] = float(value) if not pd.isna(value) else None
        
        response_data = [IndicatorDataPoint(**dp) for dp in data_points]
        
        return IndicatorResponse(
            symbol=symbol,
            period=period,
            data=response_data
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Indicator calculation failed: {str(e)}")