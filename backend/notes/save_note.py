from notes.note_manager import save_markdown_note

def save_note(title: str, content: str) -> dict:
    """Saves a markdown note locally."""
    if not title or not content:
        return {
            "success": False,
            "message": "Title and content are required.",
            "data": {}
        }
    return save_markdown_note(title, content)
