import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from research.research_manager import news_digest_workflow

def news_digest(topic: str, period: str = "24h") -> dict:
    """
    Builds a Daily News Digest for a given topic.
    Args:
        topic: The topic of interest (e.g. AI News, Cybersecurity News).
        period: Time window (defaults to '24h').
    """
    if not topic:
        return {
            "success": False,
            "message": "Topic parameter is required.",
            "data": {}
        }
    return news_digest_workflow(topic, period)
