import redis
import json
from typing import Optional

class Cache:
    def __init__(self):
        try:
            self.client = redis.from_url("redis://localhost:6379")
            self.client.ping()
            self.connected = True
            print("✓ Redis connected")
        except:
            self.client = None
            self.connected = False
            print("✗ Redis not available - running without cache")
    
    def get(self, key: str) -> Optional[dict]:
        if not self.connected:
            return None
            
        try:
            value = self.client.get(key)
            if value:
                return json.loads(value)
        except:
            pass

        return None
    
    def set(self, key: str, value: dict, ttl: int = 60):
        """Store value in cache with expiration"""
        if not self.connected:
            return
            
        try:
            self.client.setex(key, ttl, json.dumps(value))
        except:
            pass

cache = Cache()