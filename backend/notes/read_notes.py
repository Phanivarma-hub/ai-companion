from notes.note_manager import search_notes

def read_notes(query: str = "") -> dict:
    """Reads and searches notes with fuzzy matching support."""
    try:
        results = search_notes(query)
        # Format preview list
        notes_list = []
        for r in results:
            notes_list.append({
                "title": r["title"],
                "date": r["date"],
                "preview": r["preview"],
                "filename": r["filename"]
            })
        return {
            "success": True,
            "message": f"Found {len(notes_list)} note(s).",
            "data": {
                "notes": notes_list
            }
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Failed to read/search notes: {str(e)}",
            "data": {}
        }
