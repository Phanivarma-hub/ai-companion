import os
import json
import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional

from brain.brain_db import get_db
from brain.embedding_engine import get_text_embedding
from brain.retrieval_engine import get_retrieval_engine, serialize_vector
from brain.knowledge_graph import get_knowledge_graph
from brain.entity_extractor import extract_entities_and_relations

BASE_DIR = Path(__file__).resolve().parent.parent
NOTES_DIR = BASE_DIR / "data" / "notes"

def ensure_notes_dir():
    os.makedirs(NOTES_DIR, exist_ok=True)

def sanitize_title(title: str) -> str:
    cleaned = "".join(c if c.isalnum() or c in " _-" else "-" for c in title.lower())
    cleaned = cleaned.replace(" ", "-").replace("_", "-")
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return cleaned.strip("-")

def save_markdown_note(
    title: str,
    content: str,
    category: str = "general",
    tags: Optional[List[str]] = None,
    source: str = "user"
) -> Dict[str, Any]:
    """
    Saves a note to the SQLite BrainDB (FTS + vector search) and syncs a markdown backup to disk.
    """
    ensure_notes_dir()
    today = datetime.date.today().strftime("%Y-%m-%d")
    sanitized = sanitize_title(title)
    filename = f"{today}-{sanitized}.md"
    file_path = NOTES_DIR / filename
    now = datetime.datetime.now().isoformat()
    tags_json = json.dumps(tags or [])

    # 1. Format and write markdown file on disk for backup/export
    formatted_content = content.strip()
    if not formatted_content.startswith("#"):
        formatted_content = f"# {title}\n\n{formatted_content}"
    if "Created:" not in formatted_content:
        formatted_content += f"\n\nCreated:\n{today}"

    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(formatted_content)
    except Exception as e:
        print(f"[!] Warning: Could not write markdown file on disk: {e}")

    # 2. Save into BrainDB SQLite
    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()

    # Check if a note with identical title exists
    cur.execute("SELECT id FROM notes WHERE LOWER(title) = LOWER(?)", (title.strip(),))
    row = cur.fetchone()

    if row:
        note_id = row["id"]
        cur.execute("""
            UPDATE notes
            SET content = ?, category = ?, tags = ?, source = ?, updated_at = ?
            WHERE id = ?
        """, (formatted_content, category, tags_json, source, now, note_id))
    else:
        cur.execute("""
            INSERT INTO notes (title, content, category, tags, source, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (title.strip(), formatted_content, category, tags_json, source, now, now))
        note_id = cur.lastrowid

    conn.commit()

    # 3. Vectorize into notes_vec
    try:
        text_to_embed = f"{title}\n{content}"
        vec = get_text_embedding(text_to_embed)
        if vec:
            blob = serialize_vector(vec)
            cur.execute("DELETE FROM notes_vec WHERE id = ?", (note_id,))
            cur.execute("INSERT INTO notes_vec (id, embedding) VALUES (?, ?)", (note_id, blob))
            conn.commit()
    except Exception as e:
        print(f"[!] Warning: Vector indexing failed for note {note_id}: {e}")

    # 4. Extract entities for Knowledge Graph
    try:
        kg = get_knowledge_graph()
        extracted = extract_entities_and_relations(content)
        kg.ingest_extracted_knowledge(extracted, context_source=f"note:{title}")
    except Exception as e:
        print(f"[!] Warning: Entity linking failed for note {note_id}: {e}")

    return {
        "success": True,
        "message": f"Note saved successfully as '{filename}' and indexed in Super Brain.",
        "data": {
            "id": note_id,
            "filename": filename,
            "title": title,
            "category": category,
            "date": today,
            "path": str(file_path)
        }
    }

def list_all_notes(category: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Lists all active notes from BrainDB with markdown compatibility fields.
    """
    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()

    if category:
        cur.execute("""
            SELECT id, title, content, category, tags, pinned, created_at, updated_at
            FROM notes
            WHERE archived = 0 AND category = ?
            ORDER BY pinned DESC, updated_at DESC
        """, (category,))
    else:
        cur.execute("""
            SELECT id, title, content, category, tags, pinned, created_at, updated_at
            FROM notes
            WHERE archived = 0
            ORDER BY pinned DESC, updated_at DESC
        """)

    notes = []
    for r in cur.fetchall():
        date_str = r["created_at"][:10] if r["created_at"] else ""
        content_preview = r["content"].replace(f"# {r['title']}", "").strip()
        preview = content_preview[:160] + "..." if len(content_preview) > 160 else content_preview
        filename = f"{date_str}-{sanitize_title(r['title'])}.md"
        disk_path = NOTES_DIR / filename

        notes.append({
            "id": r["id"],
            "filename": filename,
            "title": r["title"],
            "date": date_str,
            "category": r["category"],
            "preview": preview,
            "pinned": bool(r["pinned"]),
            "path": str(disk_path) if disk_path.exists() else "",
            "updated_at": r["updated_at"]
        })
    return notes

def search_notes(query: str, category: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
    """
    Searches notes using Hybrid Retrieval (Vector + FTS + RRF) with fallback to all notes.
    """
    if not query or not query.strip():
        return list_all_notes(category=category)[:limit]

    retrieval = get_retrieval_engine()
    raw_results = retrieval.search_notes(query=query.strip(), category=category, limit=limit)

    notes = []
    for r in raw_results:
        date_str = r.get("created_at", "")[:10]
        content_preview = r.get("content", "").replace(f"# {r.get('title', '')}", "").strip()
        preview = content_preview[:160] + "..." if len(content_preview) > 160 else content_preview
        filename = f"{date_str}-{sanitize_title(r['title'])}.md"
        disk_path = NOTES_DIR / filename

        notes.append({
            "id": r.get("id"),
            "filename": filename,
            "title": r.get("title"),
            "date": date_str,
            "category": r.get("category", "general"),
            "preview": preview,
            "content": r.get("content", ""),
            "path": str(disk_path) if disk_path.exists() else "",
            "rrf_score": r.get("rrf_score", 0.0)
        })

    return notes

def read_note_content(filename_or_id: Any) -> Dict[str, Any]:
    """
    Reads full note content by either integer ID, title, or filename.
    """
    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()

    row = None
    if isinstance(filename_or_id, int) or (isinstance(filename_or_id, str) and filename_or_id.isdigit()):
        cur.execute("SELECT * FROM notes WHERE id = ?", (int(filename_or_id),))
        row = cur.fetchone()
    elif isinstance(filename_or_id, str):
        clean_name = os.path.basename(filename_or_id).replace(".md", "")
        # Try finding by title or matching part
        cur.execute("SELECT * FROM notes WHERE LOWER(title) = LOWER(?)", (clean_name,))
        row = cur.fetchone()
        if not row:
            parts = clean_name.split("-", 3)
            title_search = parts[3].replace("-", " ") if len(parts) >= 4 else clean_name
            cur.execute("SELECT * FROM notes WHERE LOWER(title) LIKE LOWER(?)", (f"%{title_search}%",))
            row = cur.fetchone()

    if not row:
        # Fallback to reading disk file
        ensure_notes_dir()
        file_path = NOTES_DIR / os.path.basename(str(filename_or_id))
        if file_path.exists():
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
                return {
                    "success": True,
                    "data": {
                        "filename": file_path.name,
                        "title": file_path.stem,
                        "content": content
                    }
                }
            except Exception as e:
                return {"success": False, "message": f"Error reading file: {e}"}
        return {"success": False, "message": f"Note '{filename_or_id}' not found."}

    return {
        "success": True,
        "data": {
            "id": row["id"],
            "title": row["title"],
            "content": row["content"],
            "category": row["category"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"]
        }
    }

def update_markdown_note(filename_or_id: Any, title: str, content: str, category: str = "general") -> Dict[str, Any]:
    """Updates note content, re-vectorizes, and synchronizes with disk."""
    return save_markdown_note(title=title, content=content, category=category)

def delete_markdown_note(filename_or_id: Any) -> Dict[str, Any]:
    """Deletes note from BrainDB, FTS, vector index, and disk."""
    note_info = read_note_content(filename_or_id)
    if not note_info.get("success"):
        return {"success": False, "message": f"Note '{filename_or_id}' not found."}

    note_id = note_info["data"].get("id")
    title = note_info["data"].get("title", "")
    
    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()

    if note_id:
        cur.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        cur.execute("DELETE FROM notes_vec WHERE id = ?", (note_id,))
        conn.commit()

    # Also remove from disk
    ensure_notes_dir()
    for entry in os.scandir(NOTES_DIR):
        if entry.is_file() and sanitize_title(title) in entry.name.lower():
            try:
                os.remove(entry.path)
            except Exception:
                pass

    return {"success": True, "message": f"Note '{title}' deleted successfully."}

def get_related_notes(note_id: int, limit: int = 5) -> List[Dict[str, Any]]:
    """
    Finds semantically similar notes via KNN vector proximity in notes_vec.
    """
    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()

    # Get note vector
    cur.execute("SELECT embedding FROM notes_vec WHERE id = ?", (note_id,))
    row = cur.fetchone()
    if not row or not row["embedding"]:
        return []

    cur.execute("""
        SELECT v.id, v.distance, n.title, n.category, n.created_at
        FROM notes_vec v
        JOIN notes n ON n.id = v.id
        WHERE v.embedding MATCH ? AND v.id != ?
        ORDER BY v.distance ASC
        LIMIT ?
    """, (row["embedding"], note_id, limit))

    return [dict(r) for r in cur.fetchall()]
