import json
from datetime import datetime
from typing import Dict, Any, List, Optional

from brain.brain_db import get_db
from brain.embedding_engine import get_text_embedding
from brain.retrieval_engine import get_retrieval_engine, serialize_vector
from brain.knowledge_graph import get_knowledge_graph
from brain.entity_extractor import extract_entities_and_relations
from brain.context_builder import get_context_builder
from memory.memory_classifier import classify_message_for_memory

def save_core_memory(
    category: str,
    key: str,
    value: str,
    importance: int = 5,
    source: str = "explicit",
    tags: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Saves or updates a memory item in the unified BrainDB.
    Automatically generates embedding vector, syncs FTS, and links Knowledge Graph entities.
    """
    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()
    now = datetime.now().isoformat()
    
    clean_key = key.strip().lower().replace(" ", "_")
    clean_cat = category.strip().lower()
    clean_val = value.strip()
    tags_json = json.dumps(tags or [])

    # Check if memory already exists
    cur.execute("SELECT id FROM memories WHERE category = ? AND key = ?", (clean_cat, clean_key))
    row = cur.fetchone()

    if row:
        memory_id = row["id"]
        cur.execute("""
            UPDATE memories
            SET value = ?, importance = ?, source = ?, tags = ?, updated_at = ?
            WHERE id = ?
        """, (clean_val, importance, source, tags_json, now, memory_id))
    else:
        cur.execute("""
            INSERT INTO memories (category, key, value, importance, source, tags, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (clean_cat, clean_key, clean_val, importance, source, tags_json, now, now))
        memory_id = cur.lastrowid

    conn.commit()

    # Index embedding into memories_vec
    try:
        content_to_embed = f"{clean_cat} {clean_key}: {clean_val}"
        vec = get_text_embedding(content_to_embed)
        if vec:
            blob = serialize_vector(vec)
            # Delete old vector if exists and insert new
            cur.execute("DELETE FROM memories_vec WHERE id = ?", (memory_id,))
            cur.execute("INSERT INTO memories_vec (id, embedding) VALUES (?, ?)", (memory_id, blob))
            conn.commit()
    except Exception as e:
        print(f"[!] Warning: Failed to vectorize memory {memory_id}: {e}")

    # Extract entities and link to knowledge graph
    try:
        kg = get_knowledge_graph()
        extracted = extract_entities_and_relations(clean_val)
        kg.ingest_extracted_knowledge(extracted, context_source=f"memory:{clean_key}")
    except Exception as e:
        print(f"[!] Warning: Entity linking failed for memory {memory_id}: {e}")

    return {
        "success": True,
        "message": f"Memory saved: {clean_key} = {clean_val} (Category: {clean_cat}, Importance: {importance})",
        "data": {
            "id": memory_id,
            "category": clean_cat,
            "key": clean_key,
            "value": clean_val,
            "importance": importance
        }
    }

def retrieve_memory(query: str = "") -> Dict[str, Any]:
    """
    Retrieves memories matching a query using hybrid search (Vector + FTS + RRF).
    If query is empty, returns all memories sorted by importance.
    """
    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()

    if not query or not query.strip():
        cur.execute("""
            SELECT id, category, key, value, importance, tags, created_at, updated_at
            FROM memories
            ORDER BY importance DESC, updated_at DESC
            LIMIT 50
        """)
        rows = cur.fetchall()
        return {
            "success": True,
            "data": {"memories": [dict(r) for r in rows]}
        }

    retrieval = get_retrieval_engine()
    results = retrieval.search_memories(query=query.strip(), limit=15)
    
    return {
        "success": True,
        "data": {"memories": results}
    }

def get_memory_context() -> Dict[str, Any]:
    """
    Compiles dynamic prompt context for system instructions.
    Includes both bullet summaries and rich structured markdown sections.
    """
    builder = get_context_builder()
    summary = builder.get_prompt_context_summary()
    full_context = builder.build_dynamic_context()
    
    return {
        "summary": summary,
        "full_context": full_context
    }

def process_incoming_message_for_memory(message: str) -> Dict[str, Any]:
    """
    Background hook executed on user messages:
    1. Logs message to conversations table.
    2. Runs entity extraction to populate the Knowledge Graph continuously.
    3. Runs memory classifier to detect and save persistent facts/preferences.
    """
    if not message or len(message.strip()) < 3:
        return {"saved": False}

    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()
    now = datetime.now().isoformat()

    # 1. Log conversation turn
    try:
        cur.execute("""
            INSERT INTO conversations (timestamp, role, content, extracted)
            VALUES (?, 'user', ?, 1)
        """, (now, message.strip()))
        conn.commit()
    except Exception as e:
        print(f"[!] Error logging conversation: {e}")

    # 2. Continuous Knowledge Graph Entity Linking
    try:
        kg = get_knowledge_graph()
        extracted = extract_entities_and_relations(message)
        kg.ingest_extracted_knowledge(extracted, context_source="conversation")
    except Exception as e:
        print(f"[!] Error during conversational entity extraction: {e}")

    # 3. Classify and save long-term memories
    saved_items = []
    classification = classify_message_for_memory(message)
    if classification.get("save"):
        memories_to_save = classification.get("memories", [])
        
        # If classifier returned single top-level fields (backwards-compatibility)
        if not memories_to_save and classification.get("key") and classification.get("value"):
            memories_to_save = [{
                "category": classification.get("category", "fact"),
                "key": classification.get("key"),
                "value": classification.get("value"),
                "importance": classification.get("importance", 5)
            }]

        for mem in memories_to_save:
            cat = mem.get("category", "fact")
            k = mem.get("key")
            v = mem.get("value")
            imp = mem.get("importance", 5)
            if k and v:
                res = save_core_memory(category=cat, key=k, value=v, importance=imp, source="auto_extracted")
                saved_items.append(res["data"])

    if saved_items:
        return {
            "saved": True,
            "items": saved_items,
            "count": len(saved_items)
        }

    return {"saved": False}

def delete_memory(memory_id: int) -> Dict[str, Any]:
    """Deletes a memory and its vector embedding."""
    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()

    cur.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
    cur.execute("DELETE FROM memories_vec WHERE id = ?", (memory_id,))
    conn.commit()

    return {"success": True, "message": f"Memory {memory_id} deleted."}

def update_summaries_from_facts():
    """No-op stub for backwards compatibility since summaries are now dynamically queried."""
    pass
