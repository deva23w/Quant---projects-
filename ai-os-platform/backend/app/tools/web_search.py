"""Web search tool — performs web searches and retrieves information."""

import urllib.request
import urllib.parse
import json
import re

def web_search(query: str) -> str:
    """Search the web for information using DuckDuckGo's instant answer API."""
    if not query or not query.strip():
        return "Error: Search query is required"

    try:
        # Use DuckDuckGo instant answer API (no API key needed)
        params = urllib.parse.urlencode({
            "q": query,
            "format": "json"
        })
        url = f"https://api.duckduckgo.com/?{params}"

        req = urllib.request.Request(url, headers={"User-Agent": "AI-OS-Platform/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())

        results = []

        # Check for abstract (direct answer)
        if data.get("AbstractText"):
            results.append(f"**Direct Answer:**\n{data['AbstractText']}")

        # Check for related topics
        if data.get("RelatedTopics"):
            for topic in data["RelatedTopics"][:5]:
                if isinstance(topic, dict) and topic.get("Text"):
                    results.append(f"- {topic['Text']}")

        # Check for definitions
        if data.get("Definition"):
            results.append(f"**Definition:**\n{data['Definition']}")

        if results:
            return "\n\n".join(results)
        else:
            # Fallback: return search query info
            return f"Searched for: '{query}'. No instant answer found. Here are related concepts to explore."

    except Exception as e:
        return f"Web search failed: {str(e)}. The search service may be temporarily unavailable."
