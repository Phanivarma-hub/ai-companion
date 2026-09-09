import json
import sqlite3
from typing import Dict, Any, List
from brain.brain_db import get_db

ENTITY_COLORS = {
    "project": "#C084FC",      # Violet Neon
    "technology": "#818CF8",   # Indigo Brand
    "person": "#38BDF8",       # Sky Blue
    "topic": "#F59E0B",        # Amber
    "concept": "#FCD34D",      # Warm Yellow
    "organization": "#60A5FA", # Blue
    "location": "#34D399",     # Mint
    "default": "#94A3B8"       # Muted Slate
}

MEMORY_COLORS = {
    "preference": "#EC4899",   # Vibrant Pink
    "identity": "#A855F7",     # Deep Purple
    "goal": "#8B5CF6",         # Violet
    "habit": "#06B6D4",        # Cyan
    "fact": "#E2E8F0",         # Crisp Silver/White
    "default": "#CBD5E1"
}

def get_brain_graph_data(max_nodes: int = 500) -> Dict[str, Any]:
    """
    Compiles a comprehensive network graph of all Super Brain nodes (entities, memories,
    notes, reminders) and interconnected directional/semantic links for force-directed rendering.
    """
    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()

    nodes: List[Dict[str, Any]] = []
    links: List[Dict[str, Any]] = []
    node_id_set = set()

    # -------------------------------------------------------------
    # 1. ENTITY NODES
    # -------------------------------------------------------------
    cur.execute("""
        SELECT id, name, entity_type, description, mention_count, last_seen
        FROM entities
        ORDER BY mention_count DESC
        LIMIT 150
    """)
    entity_rows = cur.fetchall()
    entity_map = {}  # name_lower -> node_id

    for r in entity_rows:
        nid = f"ent_{r['id']}"
        node_id_set.add(nid)
        etype = r["entity_type"].lower()
        color = ENTITY_COLORS.get(etype, ENTITY_COLORS["default"])
        mention_c = r["mention_count"] or 1
        size = min(22, 6 + (mention_c * 2))

        node = {
            "id": nid,
            "rawId": r["id"],
            "label": r["name"],
            "group": "entity",
            "subType": etype,
            "description": r["description"] or f"Entity of type {etype}",
            "mentionCount": mention_c,
            "val": size,
            "color": color,
            "timestamp": r["last_seen"]
        }
        nodes.append(node)
        entity_map[r["name"].lower()] = (nid, r["name"])

    # -------------------------------------------------------------
    # 2. ENTITY RELATION LINKS (Explicit Edges)
    # -------------------------------------------------------------
    cur.execute("""
        SELECT source_id, target_id, relation_type, strength, context
        FROM entity_relations
    """)
    rel_rows = cur.fetchall()
    for r in rel_rows:
        src = f"ent_{r['source_id']}"
        tgt = f"ent_{r['target_id']}"
        if src in node_id_set and tgt in node_id_set:
            links.append({
                "source": src,
                "target": tgt,
                "type": r["relation_type"],
                "strength": min(4.0, (r["strength"] or 1.0)),
                "context": r["context"] or "",
                "color": "rgba(192, 132, 252, 0.45)"
            })

    # -------------------------------------------------------------
    # 3. MEMORY NODES
    # -------------------------------------------------------------
    cur.execute("""
        SELECT id, category, key, value, importance, source, updated_at
        FROM memories
        ORDER BY importance DESC, updated_at DESC
        LIMIT 150
    """)
    memory_rows = cur.fetchall()

    for r in memory_rows:
        nid = f"mem_{r['id']}"
        node_id_set.add(nid)
        cat = r["category"].lower()
        color = MEMORY_COLORS.get(cat, MEMORY_COLORS["default"])
        imp = r["importance"] or 5
        size = 4 + int(imp * 1.2)

        label = r["key"].replace("_", " ").title()
        val_snippet = r["value"]

        node = {
            "id": nid,
            "rawId": r["id"],
            "label": label,
            "group": "memory",
            "subType": cat,
            "description": val_snippet,
            "importance": imp,
            "source": r["source"],
            "val": size,
            "color": color,
            "timestamp": r["updated_at"]
        }
        nodes.append(node)

        # Connect memory to entities mentioned in its content
        text_lower = f"{r['key']} {val_snippet}".lower()
        for ent_name_lower, (ent_nid, _) in entity_map.items():
            if len(ent_name_lower) >= 3 and ent_name_lower in text_lower:
                links.append({
                    "source": nid,
                    "target": ent_nid,
                    "type": "relates_to",
                    "strength": 1.5,
                    "color": "rgba(226, 232, 240, 0.35)"
                })

    # -------------------------------------------------------------
    # 4. NOTES NODES
    # -------------------------------------------------------------
    cur.execute("""
        SELECT id, title, content, category, pinned, updated_at
        FROM notes
        WHERE archived = 0
        ORDER BY pinned DESC, updated_at DESC
        LIMIT 100
    """)
    note_rows = cur.fetchall()

    for r in note_rows:
        nid = f"note_{r['id']}"
        node_id_set.add(nid)
        size = 12 if r["pinned"] else 8

        node = {
            "id": nid,
            "rawId": r["id"],
            "label": r["title"],
            "group": "note",
            "subType": r["category"] or "general",
            "description": r["content"][:300] + "...",
            "fullContent": r["content"],
            "pinned": bool(r["pinned"]),
            "val": size,
            "color": "#10B981",  # Emerald Green
            "timestamp": r["updated_at"]
        }
        nodes.append(node)

        # Connect note to entities mentioned in title or content
        note_text_lower = f"{r['title']} {r['content'][:1000]}".lower()
        for ent_name_lower, (ent_nid, _) in entity_map.items():
            if len(ent_name_lower) >= 3 and ent_name_lower in note_text_lower:
                links.append({
                    "source": nid,
                    "target": ent_nid,
                    "type": "references",
                    "strength": 2.0,
                    "color": "rgba(16, 185, 129, 0.4)"
                })

    # -------------------------------------------------------------
    # 5. REMINDER NODES
    # -------------------------------------------------------------
    cur.execute("""
        SELECT id, note, category, trigger_at, recurrence, completed, fired
        FROM reminders
        ORDER BY trigger_at ASC
        LIMIT 50
    """)
    reminder_rows = cur.fetchall()

    for r in reminder_rows:
        nid = f"rem_{r['id']}"
        node_id_set.add(nid)
        is_completed = bool(r["completed"])
        color = "#64748B" if is_completed else "#F43F5E"  # Grayed out if completed, Rose neon if active

        node = {
            "id": nid,
            "rawId": r["id"],
            "label": r["note"][:28] + ("..." if len(r["note"]) > 28 else ""),
            "group": "reminder",
            "subType": r["category"] or "general",
            "description": f"Due: {r['trigger_at']} | Recurrence: {r['recurrence'] or 'None'} | Completed: {is_completed}",
            "completed": is_completed,
            "triggerAt": r["trigger_at"],
            "recurrence": r["recurrence"],
            "val": 6,
            "color": color,
            "timestamp": r["trigger_at"]
        }
        nodes.append(node)

        # Connect reminder to entities mentioned
        rem_text_lower = r["note"].lower()
        for ent_name_lower, (ent_nid, _) in entity_map.items():
            if len(ent_name_lower) >= 3 and ent_name_lower in rem_text_lower:
                links.append({
                    "source": nid,
                    "target": ent_nid,
                    "type": "tracks",
                    "strength": 1.5,
                    "color": "rgba(244, 63, 94, 0.35)"
                })

    # -------------------------------------------------------------
    # 6. SEMANTIC PROXIMITY LINKS (Vector Similarity via sqlite-vec)
    # -------------------------------------------------------------
    try:
        cur.execute("SELECT id, embedding FROM notes_vec LIMIT 20")
        note_vecs = cur.fetchall()
        for nv in note_vecs:
            src_note_id = f"note_{nv['id']}"
            if src_note_id not in node_id_set or not nv["embedding"]:
                continue

            # Find semantically proximate notes
            cur.execute("""
                SELECT id, distance FROM notes_vec
                WHERE embedding MATCH ? AND id != ?
                ORDER BY distance ASC
                LIMIT 2
            """, (nv["embedding"], nv["id"]))
            for match in cur.fetchall():
                tgt_note_id = f"note_{match['id']}"
                dist = match["distance"]
                # Cosine distance threshold: <= 0.35 indicates strong semantic overlap
                if tgt_note_id in node_id_set and dist <= 0.35:
                    links.append({
                        "source": src_note_id,
                        "target": tgt_note_id,
                        "type": "semantic_similarity",
                        "distance": dist,
                        "strength": max(0.5, 2.0 - (dist * 4)),
                        "color": "rgba(129, 140, 248, 0.3)"  # Indigo glow
                    })

            # Find semantically proximate memories
            cur.execute("""
                SELECT id, distance FROM memories_vec
                WHERE embedding MATCH ?
                ORDER BY distance ASC
                LIMIT 2
            """, (nv["embedding"],))
            for match in cur.fetchall():
                tgt_mem_id = f"mem_{match['id']}"
                dist = match["distance"]
                if tgt_mem_id in node_id_set and dist <= 0.35:
                    links.append({
                        "source": src_note_id,
                        "target": tgt_mem_id,
                        "type": "semantic_similarity",
                        "distance": dist,
                        "strength": max(0.5, 2.0 - (dist * 4)),
                        "color": "rgba(129, 140, 248, 0.3)"
                    })
    except Exception as e:
        print(f"[!] Warning: Semantic proximity link generation skipped: {e}")

    # Deduplicate links (undirected pair deduplication)
    seen_pairs = set()
    deduped_links = []
    for l in links:
        pair = tuple(sorted([l["source"], l["target"]]))
        if pair not in seen_pairs and l["source"] != l["target"]:
            seen_pairs.add(pair)
            deduped_links.append(l)

    return {
        "nodes": nodes,
        "links": deduped_links,
        "stats": {
            "totalNodes": len(nodes),
            "totalLinks": len(deduped_links),
            "entities": len([n for n in nodes if n["group"] == "entity"]),
            "memories": len([n for n in nodes if n["group"] == "memory"]),
            "notes": len([n for n in nodes if n["group"] == "note"]),
            "reminders": len([n for n in nodes if n["group"] == "reminder"])
        }
    }
