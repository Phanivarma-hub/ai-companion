import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from research.research_manager import scrape_url_workflow

def scrape_url(url: str) -> dict:
    """
    Scrapes the raw text content of a single webpage.
    Args:
        url: The web URL to scrape.
    """
    if not url:
        return {
            "success": False,
            "message": "URL parameter is required.",
            "data": {}
        }
    return scrape_url_workflow(url)
