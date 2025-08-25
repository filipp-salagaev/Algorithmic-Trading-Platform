import datetime
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import time

from .routes import market_data, analytics
from ..utils.metrics import log_metric

app = FastAPI(
    title='Financial Data API',
    version='0.1.0',
    description='Simple financial data aggregation'
)

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers['X-Process-Time'] = str(process_time)
    log_metric("request_time", process_time)
    return response

app.include_router(market_data.router, prefix="/api/v1")

@app.get("/")
def read_root():
    return {
        "name": "Financial Data API",
        "version": "0.1.0",
        "endpoints": [
            "api/v1/quote/{symbol}",
            "api/v1/historical/{symbol}",
            "/docs - Interactive doc"
        ]
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }