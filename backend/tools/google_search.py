import json
import urllib.request
import urllib.error
import urllib.parse
import os
from typing import Dict, Any

def google_search(query: str) -> Dict[str, Any]:
    """
    Search the internet for real-time information using the Serper API.
    Returns the top 5 organic search results (title, link, and snippet).
    """
    from config import config_manager
    api_key = config_manager.get("serper_api_key")
    if not api_key:
        return {
            "success": False,
            "message": "Serper API key is missing. Please configure 'serper_api_key' in settings.",
            "data": {}
        }

    if not query:
        return {
            "success": False,
            "message": "Google Search query cannot be empty.",
            "data": {}
        }

    url = "https://google.serper.dev/search"
    headers = {
        "X-API-KEY": api_key,
        "Content-Type": "application/json"
    }
    payload = json.dumps({"q": query, "num": 5})

    try:
        req = urllib.request.Request(
            url, 
            data=payload.encode("utf-8"), 
            headers=headers, 
            method="POST"
        )
        # 10 second timeout for responsiveness
        with urllib.request.urlopen(req, timeout=10) as response:
            res_data = json.loads(response.read().decode("utf-8"))

        results = []
        organic = res_data.get("organic", [])
        for item in organic[:5]:
            results.append({
                "title": item.get("title", ""),
                "link": item.get("link", ""),
                "snippet": item.get("snippet", "")
            })

        if not results:
            return {
                "success": True,
                "message": f"No organic search results found for '{query}'.",
                "data": {"results": []}
            }

        return {
            "success": True,
            "message": f"Retrieved top {len(results)} search results.",
            "data": {"results": results}
        }
    except urllib.error.HTTPError as he:
        return {
            "success": False,
            "message": f"Serper API HTTP error: {he.reason} (Status {he.code})",
            "data": {}
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Google Search failed: {str(e)}",
            "data": {}
        }
