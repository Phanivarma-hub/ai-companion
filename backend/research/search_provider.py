import json
import urllib.request
import urllib.parse
from typing import List, Dict, Any
import sys
import os

# Adjust path to import from backend
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

def search(query: str, num_results: int = 10) -> List[Dict[str, str]]:
    """
    Executes search query via Serper API.
    Returns:
        List of dicts: [{"title": "...", "url": "...", "snippet": "..."}]
    """
    api_key = config.get_serper_api_key()
    if not api_key:
        print("[!] SERPER_API_KEY is not configured.")
        return []

    url = "https://google.serper.dev/search"
    headers = {
        "X-API-KEY": api_key,
        "Content-Type": "application/json"
    }
    
    payload = {
        "q": query,
        "num": num_results
    }
    
    try:
        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data_bytes, headers=headers, method="POST")
        
        with urllib.request.urlopen(req, timeout=15) as response:
            res = json.loads(response.read().decode("utf-8"))
            
        results = []
        organic = res.get("organic", [])
        for item in organic:
            results.append({
                "title": item.get("title", ""),
                "url": item.get("link", ""),
                "snippet": item.get("snippet", "")
            })
        return results
    except Exception as e:
        print(f"[!] Serper search failed for query '{query}': {str(e)}")
        return []
