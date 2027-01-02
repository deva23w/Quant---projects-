"""GitHub API tool — interacts with GitHub."""

import urllib.request
import json

def github_api(operation: str, params: dict = None) -> str:
    """Interact with GitHub API."""
    params = params or {}
    token = params.get("token", "")  # Token should be provided via secure storage

    base_url = "https://api.github.com"

    if operation == "search_repos":
        query = params.get("query", "")
        url = f"{base_url}/search/repositories?q={urllib.parse.quote(query)}&sort=stars&per_page=5"
    elif operation == "get_repo":
        repo = params.get("repo", "")
        url = f"{base_url}/repos/{repo}"
    elif operation == "get_repo_contents":
        repo = params.get("repo", "")
        path = params.get("path", "")
        url = f"{base_url}/repos/{repo}/contents/{path}" if path else f"{base_url}/repos/{repo}/contents"
    else:
        return f"Error: Unknown operation '{operation}'. Supported: search_repos, get_repo, get_repo_contents"

    headers = {"Accept": "application/vnd.github.v3+json", "User-Agent": "AI-OS-Platform"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())

        if operation == "search_repos":
            results = []
            for repo in data.get("items", [])[:5]:
                results.append(f"- {repo['full_name']}: {repo['description']} (⭐ {repo['stargazers_count']})")
            return "\n".join(results) if results else "No repos found."

        elif operation == "get_repo":
            return json.dumps({
                "name": data.get("full_name"),
                "description": data.get("description"),
                "stars": data.get("stargazers_count"),
                "language": data.get("language"),
                "url": data.get("html_url")
            }, indent=2)

        elif operation == "get_repo_contents":
            if isinstance(data, list):
                return "\n".join(f"- {item['name']} ({item['type']})" for item in data[:20])
            return json.dumps(data, indent=2)[:2000]

    except urllib.error.HTTPError as e:
        return f"GitHub API error: {e.code} - {e.reason}"
    except Exception as e:
        return f"GitHub request failed: {str(e)}"

import urllib.parse
