"""Middleware for the API Gateway — authentication, logging, timing."""

import time
import json
from datetime import datetime

def log_request(handler, method, path, status, latency):
    """Structured request logging."""
    log_entry = f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] {method} {path} → {status} ({latency:.2f}ms)'
    print(log_entry)

def authenticate(handler):
    """Simple API key authentication middleware."""
    api_key = handler.headers.get("X-API-Key")
    if api_key:
        # In production, validate against database or key store
        return True
    return True  # Allow for demo; set to False in production

def time_request(handler):
    """Measure request processing time."""
    handler._start_time = time.time()

def get_elapsed(handler):
    """Get elapsed time since request started."""
    return (time.time() - getattr(handler, "_start_time", time.time())) * 1000
