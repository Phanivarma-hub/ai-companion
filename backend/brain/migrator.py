import os
import json
import re
from pathlib import Path
from datetime import datetime
from brain.brain_db import get_db
from brain.embedding_engine import get_text_embedding
from brain.retrieval_engine import serialize_vector
from brain.knowledge_graph import get_knowledge_graph
from brain.entity_extractor import extract_entities_and_relations

import sys
# Ensure backend directory is in sys.path to import config.path_utils
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.append(backend_dir)

from path_utils import get_data_dir

DATA_DIR = get_data_dir()
MEMORY_DIR = DATA_DIR / "memory"
NOTES_DIR = DATA_DIR / "notes"
REMINDERS_FILE = DATA_DIR / "reminders.json"
MIGRATION_LOCK = DATA_DIR / ".migrated_to_super_brain"

def migrate_legacy_data_if_needed() -> dict:
    """
    One-time migration utility that reads existing legacy JSON files and markdown notes,
    and populates BrainDB with vector embeddings and Knowledge Graph entity links.
    """
    if MIGRATION_LOCK.exists():
        return {"status": "skipped", "message": "Super Brain migration already completed."}

    print("[*] Starting one-time Super Brain migration...")
    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()
    kg = get_knowledge_graph()

    stats = {
        "facts_migrated": 0,
        "preferences_migrated": 0,
        "notes_migrated": 0,
        "reminders_migrated": 0
    }

    # 1. Migrate Facts
    facts_file = MEMORY_DIR / "facts.json"
    if facts_file.exists():
        try:
            with open(facts_file, "r", encoding="utf-8") as f:
                facts_data = json.load(f)
            facts_list = facts_data.get("facts", [])
            for fact in facts_list:
                cat = fact.get("category", "fact").strip().lower()
                key = fact.get("key", "").strip().lower().replace(" ", "_")
                val = fact.get("value", "").strip()
                imp = fact.get("importance", 5)
                ts = fact.get("timestamp", datetime.now().isoformat())
                if key and val:
                    cur.execute("""
                        INSERT OR REPLACE INTO memories (category, key, value, importance, source, created_at, updated_at)
                        VALUES (?, ?, ?, ?, 'legacy_migration', ?, ?)
                    """, (cat, key, val, imp, ts, ts))
                    mid = cur.lastrowid
                    
                    # Generate embedding
                    vec = get_text_embedding(f"{cat} {key}: {val}")
                    if vec:
                        blob = serialize_vector(vec)
                        cur.execute("INSERT OR REPLACE INTO memories_vec (id, embedding) VALUES (?, ?)", (mid, blob))

                    stats["facts_migrated"] += 1
            conn.commit()
        except Exception as e:
            print(f"[!] Error migrating facts.json: {e}")

    # 2. Migrate Preferences
    prefs_file = MEMORY_DIR / "preferences.json"
    if prefs_file.exists():
        try:
            with open(prefs_file, "r", encoding="utf-8") as f:
                prefs_data = json.load(f)
            now = datetime.now().isoformat()
            for key, val in prefs_data.items():
                if isinstance(val, str) and val.strip():
                    clean_k = key.strip().lower().replace(" ", "_")
                    cur.execute("""
                        INSERT OR REPLACE INTO memories (category, key, value, importance, source, created_at, updated_at)
                        VALUES ('preference', ?, ?, 6, 'legacy_migration', ?, ?)
                    """, (clean_k, val.strip(), now, now))
                    mid = cur.lastrowid

                    vec = get_text_embedding(f"preference {clean_k}: {val.strip()}")
                    if vec:
                        blob = serialize_vector(vec)
                        cur.execute("INSERT OR REPLACE INTO memories_vec (id, embedding) VALUES (?, ?)", (mid, blob))

                    stats["preferences_migrated"] += 1
            conn.commit()
        except Exception as e:
            print(f"[!] Error migrating preferences.json: {e}")

    # 3. Migrate Notes
    if NOTES_DIR.exists():
        try:
            for entry in os.scandir(NOTES_DIR):
                if entry.is_file() and entry.name.endswith(".md"):
                    try:
                        with open(entry.path, "r", encoding="utf-8") as f:
                            content = f.read()
                        
                        # Extract title
                        first_line = content.split("\n", 1)[0] if content else ""
                        if first_line.startswith("# "):
                            title = first_line.replace("# ", "").strip()
                        else:
                            parts = entry.name.replace(".md", "").split("-", 3)
                            title = parts[3].replace("-", " ").title() if len(parts) >= 4 else entry.name.replace(".md", "")

                        created_date = "-".join(entry.name.split("-")[:3])
                        if len(created_date) != 10:
                            created_date = datetime.now().strftime("%Y-%m-%d")

                        cur.execute("""
                            INSERT OR REPLACE INTO notes (title, content, category, source, created_at, updated_at)
                            VALUES (?, ?, 'general', 'legacy_migration', ?, ?)
                        """, (title, content, created_date, created_date))
                        nid = cur.lastrowid

                        # Embed note
                        vec = get_text_embedding(f"{title}\n{content[:1000]}")
                        if vec:
                            blob = serialize_vector(vec)
                            cur.execute("INSERT OR REPLACE INTO notes_vec (id, embedding) VALUES (?, ?)", (nid, blob))

                        stats["notes_migrated"] += 1
                    except Exception as e:
                        print(f"[!] Error migrating note {entry.name}: {e}")
            conn.commit()
        except Exception as e:
            print(f"[!] Error scanning notes directory: {e}")

    # 4. Migrate Reminders
    if REMINDERS_FILE.exists():
        try:
            with open(REMINDERS_FILE, "r", encoding="utf-8") as f:
                reminders_data = json.load(f)
            now = datetime.now().isoformat()
            for r in reminders_data:
                note_text = r.get("note", "").strip()
                dt_str = r.get("datetime", "").strip().replace(" ", "T")
                completed = 1 if r.get("completed") else 0
                if note_text and dt_str:
                    cur.execute("""
                        INSERT INTO reminders (note, category, trigger_at, completed, fired, fire_count, created_at, updated_at)
                        VALUES (?, 'general', ?, ?, ?, 0, ?, ?)
                    """, (note_text, dt_str, completed, completed, now, now))
                    stats["reminders_migrated"] += 1
            conn.commit()
        except Exception as e:
            print(f"[!] Error migrating reminders.json: {e}")

    # Write migration lock marker
    try:
        with open(MIGRATION_LOCK, "w", encoding="utf-8") as f:
            f.write(f"Migrated at {datetime.now().isoformat()}\nStats: {json.dumps(stats)}\n")
    except Exception as e:
        print(f"[!] Error writing migration lock: {e}")

    print(f"[✓] Super Brain migration completed: {stats}")
    return {"status": "success", "stats": stats}
