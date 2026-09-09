import json
import urllib.request
import urllib.error
import time
from functools import lru_cache
from typing import List, Optional

from config import config_manager

# Rate limiting settings
_last_api_call = 0.0
_MIN_DELAY = 1.0  # Max ~60 requests per minute

@lru_cache(maxsize=256)
def get_text_embedding_cached(text: str) -> Optional[tuple]:
    """
    LRU cached wrapper to avoid re-embedding identical text.
    Returns a tuple of floats instead of a list so it can be hashed by lru_cache.
    """
    res = _get_text_embedding_raw(text)
    if res:
        return tuple(res)
    return None

def get_text_embedding(text: str) -> Optional[List[float]]:
    """
    Public entry point for single embedding.
    """
    res = get_text_embedding_cached(text)
    if res:
        return list(res)
    return None

def _get_text_embedding_raw(text: str) -> Optional[List[float]]:
    global _last_api_call
    api_key = config_manager.get("gemini_api_key")
    if not api_key:
        print("[!] GEMINI_API_KEY missing. Embedding failed.")
        return None
    
    api_key = api_key.strip().strip('"').strip("'")
    
    # Rate limit enforcement
    now = time.time()
    elapsed = now - _last_api_call
    if elapsed < _MIN_DELAY:
        time.sleep(_MIN_DELAY - elapsed)
        
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-embedding-2:embedContent?key={api_key}"
    
    payload = {
        "model": "models/gemini-embedding-2",
        "content": {
            "parts": [
                {"text": text}
            ]
        },
        "outputDimensionality": 768
    }
    
    req_body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=req_body,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    
    _last_api_call = time.time()
    
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            values = data.get("embedding", {}).get("values", [])
            return values
    except urllib.error.HTTPError as e:
        print(f"[!] Embedding API Error {e.code}: {e.read().decode('utf-8')}")
        return None
    except Exception as e:
        print(f"[!] Unexpected error during embedding: {str(e)}")
        return None
