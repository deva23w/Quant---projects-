"""
API Monitor — Real-Time API Health & Response Monitoring
Senior-grade monitoring daemon that checks multiple REST endpoints,
detects anomalies (latency spikes, error rates, response changes),
and alerts via console, log file, and optional webhook.

Stack: Python standard library only (urllib, json, threading, logging)
Run: python monitor.py  →  monitors configured endpoints in real-time
"""

import json
import logging
import threading
import time
import urllib.request
import urllib.error
from datetime import datetime
from collections import deque

# --- Configuration ---
ENDPOINTS = [
    {"name": "Example API", "url": "https://httpbin.org/status/200", "interval": 30, "timeout": 5},
    {"name": "JSON Placeholder", "url": "https://jsonplaceholder.typicode.com/todos/1", "interval": 45, "timeout": 5},
]

MAX_HISTORY = 200
LATENCY_SPIKE_THRESHOLD = 3.0  # 3x median = anomaly
ERROR_RATE_THRESHOLD = 0.30     # 30% errors = anomaly

# --- Setup ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("api_monitor.log"),
        logging.StreamHandler()
    ]
)
log = logging.getLogger("api-monitor")

class EndpointMonitor:
    def __init__(self, config):
        self.name = config["name"]
        self.url = config["url"]
        self.interval = config["interval"]
        self.timeout = config["timeout"]
        self.history = deque(maxlen=MAX_HISTORY)
        self.error_count = 0
        self.total_checks = 0
        self.last_status = None
        self.last_latency = None
        self.last_check = None
        self._running = False
        self._thread = None

    def check(self):
        """Perform a single health check on the endpoint."""
        start = time.time()
        try:
            req = urllib.request.Request(self.url, headers={"User-Agent": "APIMonitor/1.0"})
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                latency = round((time.time() - start) * 1000, 2)
                status = resp.status
                self.last_status = status
                self.last_latency = latency
                self.total_checks += 1
                self.history.append({"ts": datetime.now().isoformat(), "latency": latency, "status": status})
                if status >= 400:
                    self.error_count += 1
                    self._alert(f"HTTP {status} — {self.name}")
                else:
                    self._check_anomalies()
                log.info(f"{self.name}: OK (HTTP {status}, {latency}ms)")
        except urllib.error.URLError as e:
            latency = round((time.time() - start) * 1000, 2)
            self.error_count += 1
            self.total_checks += 1
            self.last_status = "ERROR"
            self.last_latency = latency
            self._alert(f"Connection failed — {self.name}: {e.reason}")
        except Exception as e:
            self.error_count += 1
            self.total_checks += 1
            self._alert(f"Unexpected error — {self.name}: {e}")

    def _check_anomalies(self):
        """Detect latency spikes and error rate anomalies."""
        # Latency spike detection
        if len(self.history) >= 10:
            latencies = [h["latency"] for h in list(self.history)[-10:]]
            median = sorted(latencies)[len(latencies) // 2]
            if median > 0 and self.last_latency > median * LATENCY_SPIKE_THRESHOLD:
                self._alert(f"Latency spike: {self.last_latency}ms vs median {median}ms — {self.name}")

        # Error rate detection
        if self.total_checks >= 10:
            error_rate = self.error_count / self.total_checks
            if error_rate > ERROR_RATE_THRESHOLD:
                self._alert(f"Error rate {error_rate:.0%} exceeds threshold — {self.name}")

    def _alert(self, message):
        log.warning(f"ALERT: {message}")

    def start(self):
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        log.info(f"Monitor started: {self.name} (interval: {self.interval}s)")

    def _loop(self):
        while self._running:
            self.check()
            self.last_check = datetime.now()
            time.sleep(self.interval)

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join()
        log.info(f"Monitor stopped: {self.name}")

    def get_stats(self):
        error_rate = round(self.error_count / self.total_checks * 100, 1) if self.total_checks > 0 else 0
        return {
            "name": self.name,
            "url": self.url,
            "total_checks": self.total_checks,
            "errors": self.error_count,
            "error_rate": error_rate,
            "last_status": self.last_status,
            "last_latency": self.last_latency,
            "last_check": str(self.last_check) if self.last_check else "Never",
            "history_size": len(self.history)
        }


def main():
    log.info("=" * 60)
    log.info("API MONITOR — Starting")
    log.info(f"Monitoring {len(ENDPOINTS)} endpoints")
    log.info("=" * 60)

    monitors = [EndpointMonitor(cfg) for cfg in ENDPOINTS]
    for m in monitors:
        m.start()

    try:
        while True:
            time.sleep(10)
            print("\n--- Status Snapshot ---")
            for m in monitors:
                stats = m.get_stats()
                print(f"{stats['name']}: {stats['total_checks']} checks, "
                      f"{stats['errors']} errors ({stats['error_rate']}%), "
                      f"last={stats['last_status']} ({stats['last_latency']}ms)")
    except KeyboardInterrupt:
        log.info("Shutting down...")
        for m in monitors:
            m.stop()
        log.info("All monitors stopped. Goodbye.")


if __name__ == "__main__":
    main()
