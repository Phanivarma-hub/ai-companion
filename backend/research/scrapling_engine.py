import sys
import os
from typing import Dict, Any

# Ensure Scrapling is installed and fallback handles missing packages gracefully
try:
    from scrapling.fetchers import Fetcher, DynamicFetcher
except ImportError:
    # Safe fallback if library is not ready
    Fetcher = None
    DynamicFetcher = None

def extract_page(url: str) -> Dict[str, Any]:
    """
    Fetches web content using Scrapling Fetcher, with DynamicFetcher fallback.
    Returns:
        Dict: {"title": str, "url": str, "content": str, "word_count": int}
    """
    result = {
        "title": "",
        "url": url,
        "content": "",
        "word_count": 0
    }

    if not Fetcher or not DynamicFetcher:
        print("[!] Scrapling is not fully installed or imported.")
        return result

    # 1. Try static Fetcher
    try:
        print(f"[*] Trying static Fetcher for: {url}")
        response = Fetcher.get(url, timeout=20)
        if response and response.html_content:
            # Simple check if title can be extracted, standard css query
            title = ""
            try:
                title = response.css("title::text").get()
            except Exception:
                pass
            
            result["title"] = title or ""
            result["content"] = response.html_content
            result["word_count"] = len(response.html_content.split())
            print(f"[+] Static Fetcher success: {len(result['content'])} chars fetched.")
            return result
    except Exception as e:
        print(f"[!] Static Fetcher failed for {url}: {str(e)}")

    # 2. Try DynamicFetcher fallback
    try:
        print(f"[*] Static Fetcher failed. Trying DynamicFetcher for: {url}")
        response = DynamicFetcher.fetch(url, headless=True, timeout=30)
        if response and response.html_content:
            title = ""
            try:
                title = response.css("title::text").get()
            except Exception:
                pass
            
            result["title"] = title or ""
            result["content"] = response.html_content
            result["word_count"] = len(response.html_content.split())
            print(f"[+] DynamicFetcher success: {len(result['content'])} chars fetched.")
            return result
    except Exception as e:
        print(f"[!] DynamicFetcher fallback failed for {url}: {str(e)}")

    # 3. Partial result fallback
    print(f"[!] All Fetchers failed for {url}. Returning empty/partial result.")
    return result
