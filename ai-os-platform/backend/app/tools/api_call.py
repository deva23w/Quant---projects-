"""API call tool — makes external API requests with SSRF protection."""

import urllib.request
import urllib.error
import json
from app.core.security import SSRFProtection

def api_request(url: str, method: str = "GET", data: str = None) -> str:
    """Make an external API request."""
    # SSRF protection
    valid, error = SSRFProtection.validate_url(url)
    if not valid:
        return f"Error: {error}"

    headers = {"User-Agent": "AI-OS-Platform/1.0", "Accept": "application/json"}
    method = method.upper()

    try:
        if method == "GET":
            req = urllib.request.Request(url, headers=headers, method="GET")
        elif method == "POST":
            headers["Content-Type"] = "application/json"
            if data is None:
                data = "{}"
            req = urllib.request.Request(url, data=data.encode(), headers=headers, method="POST")
        elif method == "PUT":
            headers["Content-Type"] = "application/json"
            req = urllib.request.Request(url, data=data.encode() if data else b"{}", headers=headers, method="PUT")
        elif method == "DELETE":
            req = urllib.request.Request(url, headers=headers, method="DELETE")
        else:
            return f"Error: Unsupported method '{method}'. Supported: GET, POST, PUT, DELETE"

        with urllib.request.urlopen(req, timeout=10) as resp:
            content = resp.read()
            try:
                return json.dumps(json.loads(content), indent=2)[:5000]
            except json.JSONDecodeError:
                return content.decode('utf-8', errors='replace')[:5000]

    except urllib.error.HTTPError as e:
        return f"HTTP Error {e.code}: {e.reason}"
    except urllib.error.URLError as e:
        return f"URL Error: {e.reason}"
    except Exception as e:
        return f"API request failed: {str(e)}"
