import os
import json
import time
from typing import Dict, Any, Optional

from path_utils import get_data_dir, atomic_write_json
from pathlib import Path

DATA_DIR = str(get_data_dir())
RESEARCH_CACHE_FILE = os.path.join(DATA_DIR, "research_cache.json")
NEWS_CACHE_FILE = os.path.join(DATA_DIR, "news_cache.json")

RESEARCH_CACHE_DURATION = 6 * 60 * 60  # 6 hours in seconds
NEWS_CACHE_DURATION = 1 * 60 * 60      # 1 hour in seconds

def _ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)

def _read_cache(file_path: str) -> Dict[str, Any]:
    if not os.path.exists(file_path):
        return {}
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def _write_cache(file_path: str, data: Dict[str, Any]):
    _ensure_data_dir()
    success = atomic_write_json(Path(file_path), data)
    if not success:
        print(f"[!] Failed to write cache to '{file_path}'")

def get_cached_research(topic: str) -> Optional[Dict[str, Any]]:
    """
    Checks research_cache.json for cached research topic.
    Returns:
        The cached result dict if it exists and is less than 6 hours old, else None.
    """
    cache = _read_cache(RESEARCH_CACHE_FILE)
    entry = cache.get(topic.strip().lower())
    if entry:
        timestamp = entry.get("timestamp", 0)
        if time.time() - timestamp < RESEARCH_CACHE_DURATION:
            res = entry.get("result")
            if res and isinstance(res, dict):
                # Guard against error reports in cache
                if "Unable to generate report" in res.get("report_markdown", "") or not res.get("success", True):
                    return None
            return res
    return None

def save_cached_research(topic: str, result: Dict[str, Any]):
    """
    Saves a research topic's result to research_cache.json.
    """
    if not result or not result.get("success", False) or "Unable to generate report" in result.get("report_markdown", ""):
        return
    cache = _read_cache(RESEARCH_CACHE_FILE)
    cache[topic.strip().lower()] = {
        "timestamp": time.time(),
        "result": result
    }
    _write_cache(RESEARCH_CACHE_FILE, cache)

def get_cached_news(topic: str) -> Optional[Dict[str, Any]]:
    """
    Checks news_cache.json for cached news digest.
    Returns:
        The cached news result if it exists and is less than 1 hour old, else None.
    """
    cache = _read_cache(NEWS_CACHE_FILE)
    entry = cache.get(topic.strip().lower())
    if entry:
        timestamp = entry.get("timestamp", 0)
        if time.time() - timestamp < NEWS_CACHE_DURATION:
            return entry.get("result")
    return None

def save_cached_news(topic: str, result: Dict[str, Any]):
    """
    Saves a news digest result to news_cache.json.
    """
    cache = _read_cache(NEWS_CACHE_FILE)
    cache[topic.strip().lower()] = {
        "timestamp": time.time(),
        "result": result
    }
    _write_cache(NEWS_CACHE_FILE, cache)
