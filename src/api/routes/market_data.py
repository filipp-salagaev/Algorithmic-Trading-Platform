from fastapi import APIRouter, HTTPException, Query
from typing import List

from ...core.data_manager import DataManager

router = APIRouter()

data_manager = DataManager()

@router.get("/quote/{symbol}")
async def get_quote(symbol: str):
    """
    Get real-time quote for any symbol
    
    Path parameter:
    - symbol: Stock ticker (AAPL) or crypto (BTC)
    
    Returns:
    - price, change, volume, etc.
    """
    try:
        quote = await data_manager.get_quote(symbol)
        return quote
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/historical/{symbol}")
async def get_historical(
    symbol: str, 
    period: str = Query("1mo", regex="^(1d|1w|1mo|3mo|1y)$")
):
    """
    Get historical data (placeholder for week 1)
    
    Query parameters:
    - period: Time period (1d, 1w, 1mo, 3mo, 1y)
    """
    return {
        "message": "Historical data endpoint",
        "symbol": symbol.upper(),
        "period": period,
        "note": "Full implementation coming in week 2"
    }

@router.post("/quotes")
async def get_multiple_quotes(symbols: List[str]):
    """Get quotes for multiple symbols at once"""
    if len(symbols) > 20:
        raise HTTPException(
            status_code=400,
            detail="Maximum 20 symbols per request"
        )
    
    results = {}
    for symbol in symbols:
        try:
            quote = await data_manager.get_quote(symbol)
            results[symbol] = quote
        except:
            results[symbol] = {"error": "Failed to fetch"}
    
    return results