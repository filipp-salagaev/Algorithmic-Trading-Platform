from datetime import datetime
import json

def log_metric(metric_name: str, value: float):
    """
    Log a metric with timestamp
    
    In production this might:
    - Send to Prometheus
    - Write to time-series database
    - Send to CloudWatch
    
    For now, just print it
    """
    timestamp = datetime.now().isoformat()
    
    metric = {
        "timestamp": timestamp,
        "metric": metric_name,
        "value": value
    }
    
    print(f"[METRIC] {json.dumps(metric)}")

