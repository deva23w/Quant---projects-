# API Gateway & Monitoring Platform

A production-grade **API gateway** with rate limiting, request routing, real-time metrics, and a live monitoring dashboard.

## What It Does

Acts as a reverse proxy in front of multiple upstream services:
- **Routes requests** to upstream APIs based on path prefix matching (longest prefix wins)
- **Rate limits** clients to 60 requests per minute per client (configurable)
- **Records metrics** for every request: endpoint, status code, latency
- **Detects anomalies** in real-time via the dashboard
- **Serves a live dashboard** with auto-refreshing metrics

## Architecture

```
api-gateway-platform/
├── gateway/
│   ├── core.py            # Gateway engine: routing, rate limiting, metrics
│   ├── handlers.py        # Request handlers (forward, health, metrics)
│   ├── middleware.py      # Middleware: auth, logging, timing
│   └── storage.py         # Metrics storage: in-memory + SQLite persistence
├── dashboard/             # Embedded in core.py as HTML
├── config/
└── README.md
```

## Tech Stack
- Python 3.10+ standard library only (http.server, urllib, threading, json, sqlite3)
- Zero external dependencies

## Quick Start

```bash
cd api-gateway-platform
python gateway/core.py
```

Open http://localhost:8080 for the dashboard.

## Features

### Rate Limiting
- Sliding window algorithm — 60 requests per 60 seconds per client
- Client identified by `X-Client-ID` header or IP address
- Returns HTTP 429 with `retry_after` header when limit exceeded

### Request Routing
- Path prefix matching (longest prefix wins)
- Configurable routes in code:
  ```python
  gateway.add_route("/api/json", "https://httpbin.org")
  gateway.add_route("/api/posts", "https://jsonplaceholder.typicode.com")
  ```
- Preserves HTTP method, body, and headers when forwarding

### Metrics
- **Total requests** tracked
- **Success rate** (2xx/3xx vs 4xx/5xx)
- **Average latency** across all requests
- **Per-endpoint breakdown**: count, status code, avg latency
- **Persistent storage** — metrics saved to SQLite for historical analysis

### Dashboard
Live monitoring page with:
- Stats cards (total requests, success rate, avg latency, route count)
- Request metrics table (auto-refreshing every 3 seconds)
- Configured routes display

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Monitoring dashboard |
| GET | `/api/metrics` | All gateway metrics (JSON) |
| GET | `/api/health` | Gateway health check |
| GET/POST | `/*` | Proxied to upstream services |

## Example Usage

```bash
# Routed through gateway
curl http://localhost:8080/api/posts/1

# Check metrics
curl http://localhost:8080/api/metrics

# Health check
curl http://localhost:8080/api/health
```

## Ideal For
- Monitoring production API infrastructure
- Understanding API traffic patterns
- Rate-limiting client requests
- Senior-level infrastructure and backend engineering
