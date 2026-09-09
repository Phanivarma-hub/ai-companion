from typing import Optional
from notes.note_manager import save_markdown_note

def save_note(title: str, content: str, category: str = "general") -> dict:
    """Saves a note to the Super Brain knowledge store."""
    if not title or not content:
        return {
            "success": False,
            "message": "Title and content are required.",
            "data": {}
        }
    return save_markdown_note(title=title, content=content, category=category)
