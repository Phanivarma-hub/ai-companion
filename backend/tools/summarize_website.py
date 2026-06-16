import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from research.research_manager import summarize_website_workflow

def summarize_website(url: str) -> dict:
    """
    Summarizes the content of a single webpage.
    Args:
        url: The web URL to summarize.
    """
    if not url:
        return {
            "success": False,
            "message": "URL parameter is required.",
            "data": {}
        }
    return summarize_website_workflow(url)
