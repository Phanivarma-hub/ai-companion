import sqlite3
import sqlite_vec
import os
from pathlib import Path

import sys
# Ensure backend directory is in sys.path to import config.path_utils
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.append(backend_dir)

from path_utils import get_data_dir

DATA_DIR = get_data_dir()
BRAIN_DB_PATH = DATA_DIR / "brain.db"


class BrainDB:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(BrainDB, cls).__new__(cls)
            cls._instance._init_db()
        return cls._instance
        
    def _init_db(self):
        os.makedirs(DATA_DIR, exist_ok=True)
        # Check if we need to run migrations after creation
        self.is_new = not os.path.exists(BRAIN_DB_PATH)
        
        # Connect to SQLite
        self.conn = sqlite3.connect(BRAIN_DB_PATH, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        
        # Load sqlite-vec extension
        self.conn.enable_load_extension(True)
        sqlite_vec.load(self.conn)
        self.conn.enable_load_extension(False)
        
        # Initialize schema
        self._create_tables()
        
    def get_connection(self) -> sqlite3.Connection:
        return self.conn

    def _create_tables(self):
        cur = self.conn.cursor()
        
        # 1. Memories
        cur.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                key TEXT NOT NULL,
                value TEXT NOT NULL,
                importance INTEGER DEFAULT 5,
                source TEXT DEFAULT 'explicit',
                entity_ids TEXT,
                tags TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                accessed_at TEXT,
                access_count INTEGER DEFAULT 0,
                UNIQUE(category, key)
            )
        """)
        
        cur.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
                key, value, tags,
                content='memories',
                content_rowid='id'
            )
        """)
        
        # Triggers to keep FTS synced for memories
        cur.executescript("""
            CREATE TRIGGER IF NOT EXISTS memories_ai AFTER INSERT ON memories BEGIN
                INSERT INTO memories_fts(rowid, key, value, tags) VALUES (new.id, new.key, new.value, new.tags);
            END;
            CREATE TRIGGER IF NOT EXISTS memories_ad AFTER DELETE ON memories BEGIN
                INSERT INTO memories_fts(memories_fts, rowid, key, value, tags) VALUES('delete', old.id, old.key, old.value, old.tags);
            END;
            CREATE TRIGGER IF NOT EXISTS memories_au AFTER UPDATE ON memories BEGIN
                INSERT INTO memories_fts(memories_fts, rowid, key, value, tags) VALUES('delete', old.id, old.key, old.value, old.tags);
                INSERT INTO memories_fts(rowid, key, value, tags) VALUES (new.id, new.key, new.value, new.tags);
            END;
        """)
        
        cur.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS memories_vec USING vec0(
                id INTEGER PRIMARY KEY,
                embedding float[768] distance_metric=cosine
            )
        """)
        
        # 2. Notes
        cur.execute("""
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                category TEXT DEFAULT 'general',
                tags TEXT,
                entity_ids TEXT,
                source TEXT DEFAULT 'user',
                pinned INTEGER DEFAULT 0,
                archived INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        
        cur.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS notes_fts USING fts5(
                title, content, tags,
                content='notes',
                content_rowid='id'
            )
        """)
        
        # Triggers for notes FTS
        cur.executescript("""
            CREATE TRIGGER IF NOT EXISTS notes_ai AFTER INSERT ON notes BEGIN
                INSERT INTO notes_fts(rowid, title, content, tags) VALUES (new.id, new.title, new.content, new.tags);
            END;
            CREATE TRIGGER IF NOT EXISTS notes_ad AFTER DELETE ON notes BEGIN
                INSERT INTO notes_fts(notes_fts, rowid, title, content, tags) VALUES('delete', old.id, old.title, old.content, old.tags);
            END;
            CREATE TRIGGER IF NOT EXISTS notes_au AFTER UPDATE ON notes BEGIN
                INSERT INTO notes_fts(notes_fts, rowid, title, content, tags) VALUES('delete', old.id, old.title, old.content, old.tags);
                INSERT INTO notes_fts(rowid, title, content, tags) VALUES (new.id, new.title, new.content, new.tags);
            END;
        """)
        
        cur.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS notes_vec USING vec0(
                id INTEGER PRIMARY KEY,
                embedding float[768] distance_metric=cosine
            )
        """)
        
        # 3. Entities
        cur.execute("""
            CREATE TABLE IF NOT EXISTS entities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                entity_type TEXT NOT NULL,
                description TEXT,
                aliases TEXT,
                metadata TEXT,
                first_seen TEXT NOT NULL,
                last_seen TEXT NOT NULL,
                mention_count INTEGER DEFAULT 1,
                UNIQUE(name, entity_type)
            )
        """)
        
        # 4. Entity Relations
        cur.execute("""
            CREATE TABLE IF NOT EXISTS entity_relations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_id INTEGER NOT NULL REFERENCES entities(id),
                target_id INTEGER NOT NULL REFERENCES entities(id),
                relation_type TEXT NOT NULL,
                strength REAL DEFAULT 1.0,
                context TEXT,
                created_at TEXT NOT NULL,
                UNIQUE(source_id, target_id, relation_type)
            )
        """)
        
        # 5. Reminders
        cur.execute("""
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                note TEXT NOT NULL,
                category TEXT DEFAULT 'general',
                trigger_at TEXT NOT NULL,
                recurrence TEXT,
                recurrence_end TEXT,
                snoozed_until TEXT,
                location TEXT,
                completed INTEGER DEFAULT 0,
                fired INTEGER DEFAULT 0,
                fire_count INTEGER DEFAULT 0,
                action_type TEXT DEFAULT 'reminder',
                action_payload TEXT,
                status TEXT DEFAULT 'pending',
                execution_result TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        # Non-destructive migration for existing tables
        cur.execute("PRAGMA table_info(reminders)")
        rem_columns = [row[1] for row in cur.fetchall()]
        if "action_type" not in rem_columns:
            cur.execute("ALTER TABLE reminders ADD COLUMN action_type TEXT DEFAULT 'reminder'")
        if "action_payload" not in rem_columns:
            cur.execute("ALTER TABLE reminders ADD COLUMN action_payload TEXT")
        if "status" not in rem_columns:
            cur.execute("ALTER TABLE reminders ADD COLUMN status TEXT DEFAULT 'pending'")
        if "execution_result" not in rem_columns:
            cur.execute("ALTER TABLE reminders ADD COLUMN execution_result TEXT")
        
        # 6. Conversations (Raw memory extraction source)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                extracted INTEGER DEFAULT 0
            )
        """)
        
        self.conn.commit()

# Expose a singleton instance retriever
def get_db():
    return BrainDB()
