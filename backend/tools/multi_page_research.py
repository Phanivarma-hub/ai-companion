import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from research.research_manager import multi_page_research_workflow

def multi_page_research(topic: str, max_sources: int = 20) -> dict:
    """
    Performs deep research across many sources (up to 20) for a topic.
    Args:
        topic: The topic of interest.
        max_sources: Max web sources to query (defaults to 20).
    """
    if not topic:
        return {
            "success": False,
            "message": "Topic parameter is required.",
            "data": {}
        }
    return multi_page_research_workflow(topic, max_sources)
