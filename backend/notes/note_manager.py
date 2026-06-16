import os
import datetime
import difflib
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
NOTES_DIR = BASE_DIR / "data" / "notes"

def ensure_notes_dir():
    os.makedirs(NOTES_DIR, exist_ok=True)

def sanitize_title(title: str) -> str:
    # Lowercase, replace spaces/special chars with hyphens
    cleaned = "".join(c if c.isalnum() or c in " _-" else "-" for c in title.lower())
    cleaned = cleaned.replace(" ", "-").replace("_", "-")
    # Collapse multiple hyphens
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return cleaned.strip("-")

def save_markdown_note(title: str, content: str) -> dict:
    ensure_notes_dir()
    today = datetime.date.today().strftime("%Y-%m-%d")
    sanitized = sanitize_title(title)
    filename = f"{today}-{sanitized}.md"
    file_path = NOTES_DIR / filename
    
    # Format the note content nicely
    # Check if content already starts with # title
    formatted_content = content.strip()
    if not formatted_content.startswith("#"):
        formatted_content = f"# {title}\n\n{formatted_content}"
        
    # Append created timestamp at the end if not present
    if "Created:" not in formatted_content:
        formatted_content += f"\n\nCreated:\n{today}"
        
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(formatted_content)
        return {
            "success": True,
            "message": f"Note saved successfully as '{filename}'",
            "data": {
                "filename": filename,
                "title": title,
                "date": today
            }
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Failed to save note: {str(e)}"
        }

def list_all_notes() -> list:
    ensure_notes_dir()
    notes = []
    for entry in os.scandir(NOTES_DIR):
        if entry.is_file() and entry.name.endswith(".md"):
            name = entry.name
            # Extract date and title
            parts = name.split("-", 3)
            date = "-".join(parts[:3]) if len(parts) >= 3 else ""
            title_part = parts[3].replace(".md", "").replace("-", " ").capitalize() if len(parts) >= 4 else name.replace(".md", "")
            
            try:
                with open(entry.path, "r", encoding="utf-8") as f:
                    content = f.read()
                # Extract simple preview
                preview = content.replace(f"# {title_part}", "").strip()
                preview = preview[:150] + "..." if len(preview) > 150 else preview
            except Exception:
                preview = ""
                
            notes.append({
                "filename": name,
                "title": title_part,
                "date": date,
                "preview": preview,
                "path": entry.path
            })
    return notes

def search_notes(query: str) -> list:
    all_notes = list_all_notes()
    if not query:
        return all_notes
        
    query_lower = query.lower()
    matches = []
    
    # 1. Exact or substring matching on title/content
    for note in all_notes:
        title = note["title"].lower()
        filename = note["filename"].lower()
        
        # Read full content for content search
        content = ""
        try:
            with open(note["path"], "r", encoding="utf-8") as f:
                content = f.read().lower()
        except Exception:
            pass
            
        if query_lower in title or query_lower in filename or query_lower in content:
            matches.append((note, 1.0)) # Exact/substring match gets score 1.0
            continue
            
        # 2. Fuzzy match title using difflib
        ratio = difflib.SequenceMatcher(None, query_lower, title).ratio()
        if ratio > 0.4: # Good fuzzy match threshold
            matches.append((note, ratio))
            
    # Sort by matching score descending
    matches.sort(key=lambda x: x[1], reverse=True)
    return [m[0] for m in matches]

def read_note_content(filename: str) -> dict:
    ensure_notes_dir()
    safe_filename = os.path.basename(filename)
    file_path = NOTES_DIR / safe_filename
    
    if not file_path.exists():
        return {
            "success": False,
            "message": f"Note '{safe_filename}' not found."
        }
        
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        return {
            "success": True,
            "data": {
                "filename": safe_filename,
                "content": content
            }
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Failed to read note: {str(e)}"
        }

def update_markdown_note(filename: str, title: str, content: str) -> dict:
    ensure_notes_dir()
    
    safe_filename = os.path.basename(filename)
    file_path = NOTES_DIR / safe_filename
    
    if not file_path.exists():
        return {
            "success": False,
            "message": f"Note '{safe_filename}' not found."
        }
        
    try:
        parts = safe_filename.split("-", 3)
        date_part = "-".join(parts[:3]) if len(parts) >= 3 else datetime.date.today().strftime("%Y-%m-%d")
        
        new_sanitized_title = sanitize_title(title)
        new_filename = f"{date_part}-{new_sanitized_title}.md"
        new_file_path = NOTES_DIR / new_filename
        
        formatted_content = content.strip()
        if not formatted_content.startswith("#"):
            formatted_content = f"# {title}\n\n{formatted_content}"
            
        if "Created:" not in formatted_content:
            formatted_content += f"\n\nCreated:\n{date_part}"
            
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(formatted_content)
            
        if new_filename != safe_filename:
            if new_file_path.exists():
                os.remove(new_file_path)
            os.rename(file_path, new_file_path)
            safe_filename = new_filename
            
        return {
            "success": True,
            "message": "Note updated successfully",
            "data": {
                "filename": safe_filename,
                "title": title,
                "date": date_part
            }
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Failed to update note: {str(e)}"
        }

def delete_markdown_note(filename: str) -> dict:
    ensure_notes_dir()
    safe_filename = os.path.basename(filename)
    file_path = NOTES_DIR / safe_filename
    
    if not file_path.exists():
        return {
            "success": False,
            "message": f"Note '{safe_filename}' not found."
        }
        
    try:
        os.remove(file_path)
        return {
            "success": True,
            "message": f"Note '{safe_filename}' deleted successfully."
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Failed to delete note: {str(e)}"
        }

