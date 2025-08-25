from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)

def test_read_root():
    """Test the root endpoint returns API info"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "version" in data
    assert data["name"] == "Financial Data API"

def test_health_check():
    """Test health endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_get_stock_quote():
    """Test getting a stock quote"""
    response = client.get("/api/v1/quote/AAPL")
    assert response.status_code == 200
    
    data = response.json()
    assert data["symbol"] == "AAPL"
    assert "price" in data
    assert data["price"] > 0
    assert data["source"] == "yahoo"

def test_get_crypto_quote():
    """Test getting a crypto quote"""
    response = client.get("/api/v1/quote/BTC")
    assert response.status_code == 200
    
    data = response.json()
    assert data["symbol"] == "BTC"
    assert data["source"] == "binance"

def test_invalid_symbol():
    """Test that invalid symbols return 404"""
    response = client.get("/api/v1/quote/XXXINVALIDXXX")
    assert response.status_code == 404

def test_cached_response():
    """Test that caching works"""
    response1 = client.get("/api/v1/quote/AAPL")
    data1 = response1.json()
    
    response2 = client.get("/api/v1/quote/AAPL")
    data2 = response2.json()
    
    assert data2.get("from_cache") == True
    
    assert data1["price"] == data2["price"]