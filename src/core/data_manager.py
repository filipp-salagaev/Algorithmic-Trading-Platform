import yfinance as yf
import aiohttp
from typing import Dict, List, Optional
from datetime import datetime

from .cache import cache

import os
from typing import Any
import aiohttp
import asyncio
from datetime import datetime, timedelta

API_KEY = os.getenv("ALPHA_VANTAGE_API_KEY")

class DataManager:
    def __init__(self):
        self.cache = cache
        self.cryptos = ['BTC', 'ETH', 'XRP', 'LTC', 'BCH']
        self.crypto_map = {
            'BTC': 'bitcoin',
            'ETH': 'ethereum',
            'XRP': 'ripple',
            'LTC': 'litecoin',
            'BCH': 'bitcoin-cash'
        }

    async def get_stock_quote(self, symbol: str) -> Dict:
        try:
            ticker = yf.Ticker(symbol)
            
            hist = ticker.history(period="2d")
            
            if hist.empty:
                raise Exception(f"No data available for {symbol}")
            
            latest_price = float(hist['Close'].iloc[-1])
            latest_volume = int(hist['Volume'].iloc[-1])
            
            if len(hist) >= 2:
                previous_close = float(hist['Close'].iloc[-2])
                change = latest_price - previous_close
                change_percent = (change / previous_close * 100) if previous_close > 0 else 0
            else:
                change = 0
                change_percent = 0
            
            return {
                "symbol": symbol.upper(),
                "price": round(latest_price, 2),
                "change": round(change, 2),
                "change_percent": round(change_percent, 2),
                "volume": latest_volume,
                "timestamp": datetime.now().isoformat(),
                "source": "yahoo"
            }
            
        except Exception as e:
            print(f"Error fetching {symbol}: {e}")
            raise Exception(f"Unable to fetch stock data: {str(e)}")
    
    async def get_crypto_quote(self, symbol: str) -> Dict:
        coin_id = self.crypto_map.get(symbol, symbol.lower())
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies=usd&include_24hr_change=true&include_24hr_vol=true"
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status != 200:
                    raise Exception(f"CoinGecko API error: {response.status}")
                
                data = await response.json()
                coin_data = data.get(coin_id, {})
                
                price = coin_data.get('usd', 0)
                change_percent = coin_data.get('usd_24h_change', 0)
                volume = coin_data.get('usd_24h_vol', 0)
                
                change = (price * change_percent / 100) if price > 0 else 0
                
                return {
                    "symbol": symbol.upper(),
                    "price": round(price, 2),
                    "change": round(change, 2),
                    "change_percent": round(change_percent, 2),
                    "volume": int(volume),
                    "timestamp": datetime.now().isoformat(),
                    "source": "coingecko"
                }

    async def get_quote(self, symbol: str) -> Dict:
        cache_key = f"quote:{symbol.upper()}"
        cached_data = self.cache.get(cache_key)
        if cached_data:
            cached_data["from_cache"] = True
            return cached_data
        
        symbol = symbol.upper()

        try:
            if symbol in self.cryptos:
                data = await self.get_crypto_quote(symbol)
            else:
                data = await self.get_stock_quote(symbol)

            cache.set(cache_key, data, ttl=10)

            return data
        
        except Exception as e:
            if symbol in self.cryptos:
                raise Exception(f"Failed to fetch crypto data for {symbol}: {e}")
            else:
                raise Exception(f"Failed to fetch stock data for {symbol}: {e}")

    async def get_historical_data(self, symbol: str, period: str = "1mo") -> List[Dict]:
        """
        Fetch historical OHLCV data for backtesting
        
        Args:
            symbol: Stock or crypto symbol
            period: Time period - '1d', '5d', '1mo', '3mo', '6mo', '1y', '2y', '5y'
            
        Returns:
            List of dicts with timestamp, open, high, low, close, volume
        """
        cache_key = f"historical:{symbol.upper()}:{period}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached
        
        symbol = symbol.upper()
        
        try:
            if symbol in self.cryptos:
                data = await self._get_crypto_historical(symbol, period)
            else:
                data = await self._get_stock_historical(symbol, period)
            
            self.cache.set(cache_key, data, ttl=300)
            return data
            
        except Exception as e:
            raise Exception(f"Failed to get historical data for {symbol}: {e}")
    
    async def _get_stock_historical(self, symbol: str, period: str) -> List[Dict]:
        """Get historical stock data from Yahoo Finance"""
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period=period)
        
        if hist.empty:
            raise Exception(f"No historical data available for {symbol}")
        
        result = []
        for idx, row in hist.iterrows():
            result.append({
                "timestamp": idx.isoformat(),
                "open": float(row['Open']),
                "high": float(row['High']),
                "low": float(row['Low']),
                "close": float(row['Close']),
                "volume": int(row['Volume'])
            })
        
        return result
    
    async def _get_crypto_historical(self, symbol: str, period: str) -> List[Dict]:
        """Get historical crypto data from CoinGecko"""
        coin_id = self.crypto_map.get(symbol, symbol.lower())
        
        period_to_days = {
            "1d": 1,
            "5d": 5,
            "1mo": 30,
            "3mo": 90,
            "6mo": 180,
            "1y": 365,
            "2y": 730,
            "5y": 1825
        }
        days = period_to_days.get(period, 30)
        
        url = f"https://api.coingecko.com/api/v3/coins/{coin_id}/ohlc?vs_currency=usd&days={days}"
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status != 200:
                    raise Exception(f"CoinGecko API error: {response.status}")
                
                ohlc_data = await response.json()
                
                if not ohlc_data:
                    raise Exception(f"No historical data for {symbol}")
                
                result = []
                for candle in ohlc_data:
                    timestamp, open_p, high, low, close = candle
                    
                    result.append({
                        "timestamp": datetime.fromtimestamp(timestamp/1000).isoformat(),
                        "open": round(open_p, 2),
                        "high": round(high, 2),
                        "low": round(low, 2),
                        "close": round(close, 2),
                        "volume": 0  # CoinGecko OHLC doesn't include volume
                    })
                
                return result