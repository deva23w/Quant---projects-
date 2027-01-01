"""Metrics storage for the API Gateway — in-memory with SQLite persistence."""

import sqlite3
import os
import time
from collections import defaultdict
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gateway_metrics.db")

class MetricsStore:
    def __init__(self):
        self.endpoints = defaultdict(lambda: {"count": 0, "total_latency": 0, "status": 0, "errors": 0})
        self.total_requests = 0
        self.total_errors = 0
        self.start_time = time.time()
        self._init_db()

    def _init_db(self):
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    endpoint TEXT,
                    status INTEGER,
                    latency REAL,
                    timestamp TEXT
                )
            """)
            conn.commit()
            conn.close()
        except Exception:
            pass

    def record(self, endpoint, status, latency_ms):
        self.total_requests += 1
        if status >= 400:
            self.total_errors += 1

        ep = self.endpoints[endpoint]
        ep["count"] += 1
        ep["total_latency"] += latency_ms
        ep["status"] = status
        if status >= 400:
            ep["errors"] += 1

        # Persist to SQLite
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.execute(
                "INSERT INTO metrics (endpoint, status, latency, timestamp) VALUES (?,?,?,?)",
                (endpoint, status, latency_ms, datetime.now().isoformat())
            )
            conn.commit()
            conn.close()
        except Exception:
            pass

    def get_all(self):
        endpoints_list = []
        for ep, data in self.endpoints.items():
            endpoints_list.append({
                "endpoint": ep,
                "count": data["count"],
                "status": data["status"],
                "avg_latency": data["total_latency"] / data["count"] if data["count"] else 0,
                "errors": data["errors"]
            })

        success_rate = round((self.total_requests - self.total_errors) / self.total_requests * 100, 1) if self.total_requests > 0 else 100
        avg_latency = sum(d["total_latency"] for d in self.endpoints.values()) / self.total_requests if self.total_requests > 0 else 0

        from gateway.core import APIGateway
        return {
            "total_requests": self.total_requests,
            "total_errors": self.total_errors,
            "success_rate": success_rate,
            "avg_latency": round(avg_latency, 2),
            "uptime_seconds": round(time.time() - self.start_time),
            "endpoints": endpoints_list,
            "routes": len(APIGateway().routes) if hasattr(APIGateway, "routes") else 0,
            "route_list": [{"path": p, "target": t} for p, t in self._get_routes().items()]
        }

    def _get_routes(self):
        # Get routes from the gateway instance
        for handler in HTTPServer.handle_request.__self__.__class__.__mro__:
            pass
        return {}
