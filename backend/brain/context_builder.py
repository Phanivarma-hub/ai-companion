from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from brain.brain_db import get_db
from brain.knowledge_graph import get_knowledge_graph
from brain.retrieval_engine import get_retrieval_engine

MAX_CONTEXT_CHARS = 8000  # Approximately 1800-2000 tokens

class ContextBuilder:
    def __init__(self):
        self.db = get_db()
        self.kg = get_knowledge_graph()
        self.retrieval = get_retrieval_engine()

    def build_dynamic_context(self, active_query: Optional[str] = None) -> str:
        """
        Compiles a structured, token-bounded context block from:
        1. Core User Identity & Profile (importance >= 7)
        2. User Preferences
        3. Active Projects & Knowledge Graph Entities
        4. Query-relevant Memories (if active_query is provided)
        5. Upcoming Reminders (due within 48 hours)
        6. Recent Notes
        """
        conn = self.db.get_connection()
        cur = conn.cursor()
        sections = []

        # 1. User Profile & Core Identity
        cur.execute("""
            SELECT category, key, value, importance
            FROM memories
            WHERE category IN ('identity', 'goal') OR importance >= 8
            ORDER BY importance DESC, updated_at DESC
            LIMIT 10
        """)
        core_rows = cur.fetchall()
        if core_rows:
            profile_lines = [f"- {r['key'].replace('_', ' ').title()}: {r['value']}" for r in core_rows]
            sections.append("### 👤 User Identity & Core Profile\n" + "\n".join(profile_lines))

        # 2. Preferences
        cur.execute("""
            SELECT key, value
            FROM memories
            WHERE category = 'preference'
            ORDER BY importance DESC, updated_at DESC
            LIMIT 8
        """)
        pref_rows = cur.fetchall()
        if pref_rows:
            pref_lines = [f"- Prefers {r['value']} ({r['key'].replace('_', ' ')})" for r in pref_rows]
            sections.append("### ⭐ User Preferences\n" + "\n".join(pref_lines))

        # 3. Knowledge Graph Highlights (Top Projects & People)
        top_projects = self.kg.get_top_entities(limit=5, entity_type="project")
        top_people = self.kg.get_top_entities(limit=5, entity_type="person")
        top_tech = self.kg.get_top_entities(limit=5, entity_type="technology")
        
        kg_lines = []
        for p in top_projects:
            kg_lines.append(f"- Project '{p['name']}': {p.get('description') or 'Active project'}")
        for p in top_people:
            kg_lines.append(f"- Person '{p['name']}': {p.get('description') or 'Key contact'}")
        for t in top_tech:
            kg_lines.append(f"- Tech '{t['name']}': {t.get('description') or 'Relevant tool/stack'}")

        if kg_lines:
            sections.append("### 🌐 Knowledge Graph (Key Entities)\n" + "\n".join(kg_lines))

        # 4. Relevant Memories for Active Query (if specified)
        if active_query and len(active_query.strip()) > 3:
            rel_memories = self.retrieval.search_memories(active_query, limit=5)
            if rel_memories:
                mem_lines = [f"- [{m['category'].upper()}] {m['key'].replace('_', ' ')}: {m['value']}" for m in rel_memories]
                sections.append(f"### 🔍 Contextual Memories (Re: \"{active_query}\")\n" + "\n".join(mem_lines))

        # 5. Upcoming Reminders (next 48h)
        now_str = datetime.now().isoformat()
        future_48h = (datetime.now() + timedelta(days=2)).isoformat()
        cur.execute("""
            SELECT id, note, trigger_at, category, recurrence
            FROM reminders
            WHERE completed = 0 AND trigger_at <= ?
            ORDER BY trigger_at ASC
            LIMIT 5
        """, (future_48h,))
        reminder_rows = cur.fetchall()
        if reminder_rows:
            rem_lines = []
            for r in reminder_rows:
                recur_tag = f" ({r['recurrence']})" if r["recurrence"] else ""
                rem_lines.append(f"- [Due: {r['trigger_at']}{recur_tag}] {r['note']} ({r['category']})")
            sections.append("### ⏰ Pending / Upcoming Reminders\n" + "\n".join(rem_lines))

        # 6. Recent Notes
        cur.execute("""
            SELECT id, title, category, updated_at
            FROM notes
            WHERE archived = 0
            ORDER BY pinned DESC, updated_at DESC
            LIMIT 5
        """)
        note_rows = cur.fetchall()
        if note_rows:
            note_lines = [f"- '{n['title']}' ({n['category']}) - Last updated: {n['updated_at'][:10]}" for n in note_rows]
            sections.append("### 📝 Recent Notes & Documents\n" + "\n".join(note_lines))

        # Combine sections while adhering to character limits
        full_context = "\n\n".join(sections)
        if len(full_context) > MAX_CONTEXT_CHARS:
            return full_context[:MAX_CONTEXT_CHARS] + "\n...[Context truncated for brevity]"
            
        return full_context

    def get_prompt_context_summary(self) -> List[str]:
        """
        Backwards-compatible bullet points list for prompt injection.
        """
        conn = self.db.get_connection()
        cur = conn.cursor()
        
        cur.execute("""
            SELECT category, key, value
            FROM memories
            WHERE importance >= 4
            ORDER BY importance DESC, updated_at DESC
            LIMIT 20
        """)
        rows = cur.fetchall()
        summary = []
        for r in rows:
            cat = r["category"]
            k = r["key"].replace("_", " ")
            v = r["value"]
            summary.append(f"User {cat}: {k} is {v}")
            
        return summary

_context_builder_instance = None
def get_context_builder() -> ContextBuilder:
    global _context_builder_instance
    if _context_builder_instance is None:
        _context_builder_instance = ContextBuilder()
    return _context_builder_instance
