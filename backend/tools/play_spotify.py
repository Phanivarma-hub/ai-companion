import os
import urllib.parse
from typing import Dict, Any

def play_spotify(query: str) -> Dict[str, Any]:
    """
    Opens Spotify desktop app directly and plays the specified song, artist, or playlist.
    Uses native Spotify Desktop URI system.
    """
    try:
        if not query:
            return {
                "success": False,
                "message": "Spotify search query cannot be empty.",
                "data": {}
            }
        
        encoded = urllib.parse.quote(query)
        spotify_uri = f"spotify:search:{encoded}"
        
        # Start desktop Spotify with the URI
        os.startfile(spotify_uri)
        
        return {
            "success": True,
            "message": f"Opening Spotify desktop and searching for '{query}'",
            "data": {
                "query": query,
                "uri": spotify_uri
            }
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Failed to open Spotify desktop: {str(e)}. Make sure Spotify is installed on Windows.",
            "data": {}
        }
