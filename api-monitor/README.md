# API Monitor

Real-time REST API health monitoring daemon with anomaly detection and alerting.

## Features
- **Multi-Endpoint Monitoring** — Monitor any number of REST API endpoints simultaneously
- **Anomaly Detection** — Automatically detects latency spikes (3x median) and high error rates (>30%)
- **Structured Logging** — All checks and alerts logged to console and `api_monitor.log`
- **Thread-Based** — Each endpoint monitored in its own background thread at configurable intervals
- **Zero Dependencies** — Pure Python standard library (urllib, threading, logging)
- **Real-Time Status** — Periodic snapshot of all monitored endpoints

## Stack
Python standard library only (urllib, json, threading, logging, datetime)

## Quick Start
```bash
python monitor.py
```

## Configuration
Edit `ENDPOINTS` list in `monitor.py` to add your own endpoints:
```python
ENDPOINTS = [
    {"name": "My API", "url": "https://api.example.com/health", "interval": 30, "timeout": 5},
]
```

## How It Works
1. Each endpoint is wrapped in an `EndpointMonitor` instance
2. A background thread checks each endpoint at its configured interval
3. Response time and status code are recorded in a rolling history buffer
4. Anomalies (latency spikes, error rates) trigger WARNING-level alerts
5. Status snapshots print every 10 seconds for live monitoring

## Ideal For
- Monitoring production APIs
- Uptime tracking for SaaS services
- Health checks for microservices
- Senior-level infrastructure monitoring
