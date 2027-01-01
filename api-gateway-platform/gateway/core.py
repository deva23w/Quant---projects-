"""
API Gateway & Monitoring Platform
A production-grade API gateway with rate limiting, request routing,
real-time metrics, and a monitoring dashboard.

Architecture:
    gateway/core.py      — Gateway engine (routing, rate limiting, metrics)
    gateway/handlers.py  — Request handlers (forward, health, metrics)
    gateway/middleware.py — Middleware (auth, logging, timing)
    gateway/storage.py   — Metrics storage (SQLite + in-memory cache)
    dashboard/           — Monitoring dashboard (HTML + JS)

Run: python server.py  →  http://localhost:8080
"""

import json
import time
import threading
import urllib.request
import urllib.error
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from collections import defaultdict, deque

from gateway.handlers import handle_forward, handle_metrics, handle_health
from gateway.middleware import log_request, authenticate, time_request
from gateway.storage import MetricsStore


class APIGateway:
    """Core gateway engine — routing, rate limiting, metrics."""

    def __init__(self):
        self.routes = {}
        self.rate_limits = {}  # client_id -> deque of request timestamps
        self.metrics = MetricsStore()
        self.max_requests = 60  # requests per minute per client
        self.lock = threading.Lock()

    def add_route(self, path, target_url):
        """Register a route: path prefix → upstream target URL."""
        self.routes[path] = target_url
        print(f"  [Route] {path} → {target_url}")

    def check_rate_limit(self, client_id):
        """Check if client has exceeded rate limit. Returns (allowed, retry_after)."""
        now = time.time()
        with self.lock:
            if client_id not in self.rate_limits:
                self.rate_limits[client_id] = deque(maxlen=self.max_requests)
            window = self.rate_limits[client_id]
            # Remove timestamps older than 60 seconds
            while window and now - window[0] > 60:
                window.popleft()
            if len(window) >= self.max_requests:
                retry = int(60 - (now - window[0])) + 1
                return False, retry
            window.append(now)
            return True, 0

    def route_request(self, path, method, body, headers):
        """Route a request to the correct upstream service."""
        # Find matching route (longest prefix match)
        best_match = None
        for prefix in self.routes:
            if path.startswith(prefix) and (best_match is None or len(prefix) > len(best_match)):
                best_match = prefix

        if not best_match:
            return {"error": "No route found for " + path, "status": 404}

        target = self.routes[best_match]
        upstream_path = path[len(best_match):] or "/"
        full_url = target.rstrip("/") + upstream_path

        try:
            req = urllib.request.Request(
                full_url,
                data=body,
                method=method,
                headers=headers
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = resp.read()
                return {
                    "status": resp.status,
                    "data": data,
                    "headers": dict(resp.headers)
                }
        except urllib.error.HTTPError as e:
            return {"status": e.code, "data": e.read(), "headers": dict(e.headers)}
        except Exception as e:
            return {"status": 502, "error": str(e)}

    def get_metrics(self):
        """Return current gateway metrics."""
        return self.metrics.get_all()


class GatewayHandler(BaseHTTPRequestHandler):
    gateway = None  # set before starting server

    def log_message(self, *args):
        pass  # suppress default logging

    def _send(self, code, data, content_type="application/json"):
        if isinstance(data, (dict, list)):
            data = json.dumps(data).encode()
        elif isinstance(data, str):
            data = data.encode()
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        # Dashboard
        if path == "/":
            self._send(200, self._dashboard_html(), "text/html")
            return

        # Metrics API
        if path == "/api/metrics":
            self._send(200, self.gateway.get_metrics())
            return

        # Health check
        if path == "/api/health":
            self._send(200, {"status": "healthy", "uptime": time.time(), "routes": len(self.gateway.routes)})
            return

        # Route to upstream
        client_id = self.headers.get("X-Client-ID", self.client_address[0])
        allowed, retry = self.gateway.check_rate_limit(client_id)

        if not allowed:
            self._send(429, {"error": "Rate limit exceeded", "retry_after": retry})
            return

        start = time.time()
        result = self.gateway.route_request(path, "GET", None, {})
        latency = (time.time() - start) * 1000

        self.gateway.metrics.record(path, result.get("status", 500), latency)

        if "error" in result:
            self._send(result.get("status", 500), result["error"])
        else:
            self._send(result["status"], result["data"])

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path.startswith("/api/"):
            self._send(404, {"error": "Not found"})
            return

        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length > 0 else None

        client_id = self.headers.get("X-Client-ID", self.client_address[0])
        allowed, retry = self.gateway.check_rate_limit(client_id)

        if not allowed:
            self._send(429, {"error": "Rate limit exceeded", "retry_after": retry})
            return

        start = time.time()
        result = self.gateway.route_request(path, "POST", body, dict(self.headers))
        latency = (time.time() - start) * 1000

        self.gateway.metrics.record(path, result.get("status", 500), latency)

        if "error" in result:
            self._send(result.get("status", 500), result["error"])
        else:
            self._send(result["status"], result["data"])

    def _dashboard_html(self):
        return """<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><title>API Gateway Monitor</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Segoe UI',sans-serif;background:#0f1923;color:#e0e0e0}
.header{padding:20px 30px;background:#1a2a3a;border-bottom:1px solid #2a3a4a;display:flex;justify-content:space-between;align-items:center}
.header h1{font-size:20px;color:#4a86e8}
.badge{padding:3px 10px;border-radius:12px;font-size:12px;background:#16a766;color:#fff}
.container{padding:25px 30px}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:15px;margin-bottom:25px}
.stat{background:#1a2a3a;border-radius:8px;padding:20px;border:1px solid #2a3a4a}
.stat-label{font-size:11px;text-transform:uppercase;color:#889;letter-spacing:1px}
.stat-value{font-size:28px;font-weight:700;margin-top:8px;color:#4a86e8}
.panel{background:#1a2a3a;border-radius:8px;padding:20px;border:1px solid #2a3a4a;margin-bottom:20px}
.panel h2{font-size:14px;margin-bottom:15px;color:#889;text-transform:uppercase;letter-spacing:1px}
table{width:100%;border-collapse:collapse}
th{text-align:left;padding:8px;font-size:11px;text-transform:uppercase;color:#889;border-bottom:1px solid #2a3a4a}
td{padding:8px;border-bottom:1px solid #232330;font-size:13px}
.status-200{color:#16a766}.status-4xx{color:#f5a623}.status-5xx{color:#e5484d}
.routes{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.route-card{background:#162028;border-radius:6px;padding:12px;border:1px solid #232330}
.route-path{font-family:monospace;color:#4a86e8;font-size:13px}
.route-target{font-size:11px;color:#889;margin-top:4px}
</style></head>
<body>
<div class="header"><h1>⚡ API Gateway Monitor</h1><span class="badge">● Live</span></div>
<div class="container">
<div class="stats">
<div class="stat"><div class="stat-label">Total Requests</div><div class="stat-value" id="total">—</div></div>
<div class="stat"><div class="stat-label">Success Rate</div><div class="stat-value" id="success">—</div></div>
<div class="stat"><div class="stat-label">Avg Latency</div><div class="stat-value" id="latency">—</div></div>
<div class="stat"><div class="stat-label">Routes</div><div class="stat-value" id="routes">—</div></div>
</div>
<div class="panel"><h2>Request Metrics</h2>
<table><thead><tr><th>Endpoint</th><th>Count</th><th>Status</th><th>Avg Latency</th></tr></thead>
<tbody id="metrics-body"><tr><td colspan="4">Loading...</td></tr></tbody></table>
</div>
<div class="panel"><h2>Configured Routes</h2><div class="routes" id="routes-body"></div></div>
</div>
<script>
async function load(){
  const m = await fetch('/api/metrics').then(r=>r.json());
  document.getElementById('total').textContent = m.total_requests;
  document.getElementById('success').textContent = (m.success_rate||0)+'%';
  document.getElementById('latency').textContent = (m.avg_latency||0).toFixed(1)+'ms';
  document.getElementById('routes').textContent = m.routes || 0;
  document.getElementById('metrics-body').innerHTML = m.endpoints.map(e=>`
    <tr><td style="font-family:monospace">${e.endpoint}</td><td>${e.count}</td>
    <td class="status-${e.status<300?'200':e.status<500?'4xx':'5xx'}">${e.status}</td>
    <td>${e.avg_latency.toFixed(1)}ms</td></tr>`).join('');
  document.getElementById('routes-body').innerHTML = m.route_list.map(r=>`
    <div class="route-card"><div class="route-path">${r.path}</div><div class="route-target">→ ${r.target}</div></div>`).join('');
}
load(); setInterval(load, 3000);
</script>
</body></html>"""


def main():
    gateway = APIGateway()

    print("=" * 60)
    print("API GATEWAY & MONITORING PLATFORM")
    print("=" * 60)

    # Register routes
    gateway.add_route("/api/json", "https://httpbin.org")
    gateway.add_route("/api/posts", "https://jsonplaceholder.typicode.com")

    GatewayHandler.gateway = gateway

    server = HTTPServer(("0.0.0.0", 8080), GatewayHandler)
    print(f"\nGateway running on http://localhost:8080")
    print(f"Dashboard:  http://localhost:8080")
    print(f"Metrics:    http://localhost:8080/api/metrics")
    print(f"Health:     http://localhost:8080/api/health")
    print(f"\nConfigured routes:")
    for path, target in gateway.routes.items():
        print(f"  {path} → {target}")
    print("=" * 60)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nGateway stopped.")


if __name__ == "__main__":
    main()
