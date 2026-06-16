import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from research.research_manager import research_topic_workflow

def research_topic(topic: str, sources: int = 10) -> dict:
    """
    Performs search and structured research report generation for a topic.
    Args:
        topic: The search/research topic.
        sources: Max web sources to query (defaults to 10).
    """
    if not topic:
        return {
            "success": False,
            "message": "Topic parameter is required.",
            "data": {}
        }
    return research_topic_workflow(topic, sources)
