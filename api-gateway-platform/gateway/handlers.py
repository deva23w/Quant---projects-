"""Request handlers for the API Gateway."""

def handle_forward(gateway, path, method, body, headers):
    """Forward a request to the upstream service."""
    return gateway.route_request(path, method, body, headers)

def handle_metrics(gateway):
    """Return gateway metrics."""
    return gateway.get_metrics()

def handle_health(gateway):
    """Return gateway health status."""
    return {"status": "healthy", "routes": len(gateway.routes), "uptime": gateway.metrics.start_time}
