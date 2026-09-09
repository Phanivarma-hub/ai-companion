import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from brain.brain_db import get_db

class KnowledgeGraph:
    def __init__(self):
        self.db = get_db()

    def add_or_update_entity(
        self,
        name: str,
        entity_type: str,
        description: Optional[str] = None,
        aliases: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Upserts a named entity in the knowledge graph.
        Increments mention count and refreshes timestamps.
        """
        name = name.strip()
        entity_type = entity_type.strip().lower()
        now = datetime.now().isoformat()
        conn = self.db.get_connection()
        cur = conn.cursor()

        # Check existing entity (case-insensitive name match within same type)
        cur.execute(
            "SELECT id, description, aliases, mention_count FROM entities WHERE LOWER(name) = LOWER(?) AND entity_type = ?",
            (name, entity_type)
        )
        row = cur.fetchone()

        aliases_json = json.dumps(aliases or [])
        meta_json = json.dumps(metadata or {})

        if row:
            entity_id = row["id"]
            new_count = (row["mention_count"] or 1) + 1
            
            # Merge description if provided
            desc = description if description else row["description"]
            
            # Merge aliases
            existing_aliases = []
            if row["aliases"]:
                try:
                    existing_aliases = json.loads(row["aliases"])
                except Exception:
                    pass
            combined_aliases = list(set(existing_aliases + (aliases or [])))

            cur.execute("""
                UPDATE entities
                SET description = ?,
                    aliases = ?,
                    last_seen = ?,
                    mention_count = ?
                WHERE id = ?
            """, (desc, json.dumps(combined_aliases), now, new_count, entity_id))
            conn.commit()
            return entity_id
        else:
            cur.execute("""
                INSERT INTO entities (name, entity_type, description, aliases, metadata, first_seen, last_seen, mention_count)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1)
            """, (name, entity_type, description or "", aliases_json, meta_json, now, now))
            conn.commit()
            return cur.lastrowid

    def resolve_entity_id(self, identifier: Any, default_type: str = "concept") -> int:
        """
        Resolves an entity identifier (either an integer ID or string name).
        If string name does not exist, creates it as default_type.
        """
        if isinstance(identifier, int):
            return identifier
            
        name = str(identifier).strip()
        conn = self.db.get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id FROM entities WHERE LOWER(name) = LOWER(?)", (name,))
        row = cur.fetchone()
        if row:
            return row["id"]
            
        # If not found, create new entity
        return self.add_or_update_entity(name, default_type, description=f"Entity created from relation reference.")

    def add_or_update_relation(
        self,
        source: Any,
        target: Any,
        relation_type: str,
        context: Optional[str] = None,
        strength: float = 1.0
    ) -> int:
        """
        Creates or strengthens a directional relationship edge between two entities.
        """
        source_id = self.resolve_entity_id(source, default_type="concept")
        target_id = self.resolve_entity_id(target, default_type="concept")
        
        if source_id == target_id:
            return -1  # Ignore self-loops
            
        relation_type = relation_type.strip().lower()
        now = datetime.now().isoformat()
        conn = self.db.get_connection()
        cur = conn.cursor()

        cur.execute("""
            SELECT id, strength FROM entity_relations
            WHERE source_id = ? AND target_id = ? AND relation_type = ?
        """, (source_id, target_id, relation_type))
        row = cur.fetchone()

        if row:
            rel_id = row["id"]
            new_strength = (row["strength"] or 1.0) + 0.5
            cur.execute("""
                UPDATE entity_relations
                SET strength = ?, context = COALESCE(?, context)
                WHERE id = ?
            """, (new_strength, context, rel_id))
            conn.commit()
            return rel_id
        else:
            cur.execute("""
                INSERT INTO entity_relations (source_id, target_id, relation_type, strength, context, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (source_id, target_id, relation_type, strength, context or "", now))
            conn.commit()
            return cur.lastrowid

    def get_entity(self, name_or_id: Any) -> Optional[Dict[str, Any]]:
        """
        Retrieves full entity details, including its incoming and outgoing relations.
        """
        conn = self.db.get_connection()
        cur = conn.cursor()

        if isinstance(name_or_id, int) or (isinstance(name_or_id, str) and name_or_id.isdigit()):
            cur.execute("SELECT * FROM entities WHERE id = ?", (int(name_or_id),))
        else:
            cur.execute("SELECT * FROM entities WHERE LOWER(name) = LOWER(?)", (str(name_or_id).strip(),))
            
        row = cur.fetchone()
        if not row:
            return None

        entity = dict(row)
        entity_id = entity["id"]

        # Fetch outgoing relations
        cur.execute("""
            SELECT r.id, r.relation_type, r.strength, r.context, e.id AS target_id, e.name AS target_name, e.entity_type AS target_type
            FROM entity_relations r
            JOIN entities e ON r.target_id = e.id
            WHERE r.source_id = ?
            ORDER BY r.strength DESC
        """, (entity_id,))
        entity["outgoing_relations"] = [dict(r) for r in cur.fetchall()]

        # Fetch incoming relations
        cur.execute("""
            SELECT r.id, r.relation_type, r.strength, r.context, e.id AS source_id, e.name AS source_name, e.entity_type AS source_type
            FROM entity_relations r
            JOIN entities e ON r.source_id = e.id
            WHERE r.target_id = ?
            ORDER BY r.strength DESC
        """, (entity_id,))
        entity["incoming_relations"] = [dict(r) for r in cur.fetchall()]

        return entity

    def get_related_entities(self, entity_id: int, depth: int = 1) -> List[Dict[str, Any]]:
        """
        Retrieves directly or transitively linked entities for a given entity ID.
        """
        conn = self.db.get_connection()
        cur = conn.cursor()

        cur.execute("""
            SELECT DISTINCT e.id, e.name, e.entity_type, e.description, r.relation_type, r.strength
            FROM entities e
            JOIN entity_relations r ON (r.target_id = e.id AND r.source_id = ?)
                                    OR (r.source_id = e.id AND r.target_id = ?)
            WHERE e.id != ?
            ORDER BY r.strength DESC
            LIMIT 25
        """, (entity_id, entity_id, entity_id))
        
        return [dict(r) for r in cur.fetchall()]

    def search_entities(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Fuzzy search for entities by name, alias, or description.
        """
        if not query:
            return self.get_top_entities(limit=limit)
            
        conn = self.db.get_connection()
        cur = conn.cursor()
        param = f"%{query.strip().lower()}%"
        
        cur.execute("""
            SELECT id, name, entity_type, description, mention_count, last_seen
            FROM entities
            WHERE LOWER(name) LIKE ? OR LOWER(description) LIKE ? OR LOWER(aliases) LIKE ?
            ORDER BY mention_count DESC
            LIMIT ?
        """, (param, param, param, limit))
        
        return [dict(r) for r in cur.fetchall()]

    def get_top_entities(self, limit: int = 20, entity_type: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Returns the most frequently referenced entities in the knowledge graph.
        """
        conn = self.db.get_connection()
        cur = conn.cursor()

        if entity_type:
            cur.execute("""
                SELECT id, name, entity_type, description, mention_count, last_seen
                FROM entities
                WHERE entity_type = ?
                ORDER BY mention_count DESC
                LIMIT ?
            """, (entity_type.lower(), limit))
        else:
            cur.execute("""
                SELECT id, name, entity_type, description, mention_count, last_seen
                FROM entities
                ORDER BY mention_count DESC
                LIMIT ?
            """, (limit,))

        return [dict(r) for r in cur.fetchall()]

    def ingest_extracted_knowledge(self, extraction_result: Dict[str, Any], context_source: str = "conversation") -> Dict[str, Any]:
        """
        Convenience orchestrator to save entities and wire their relations from extractor output.
        """
        saved_entities = []
        saved_relations = []
        name_to_id = {}

        for ent in extraction_result.get("entities", []):
            name = ent.get("name")
            etype = ent.get("type", "concept")
            desc = ent.get("description", "")
            aliases = ent.get("aliases", [])
            if name:
                eid = self.add_or_update_entity(name, etype, description=desc, aliases=aliases)
                name_to_id[name.lower()] = eid
                saved_entities.append({"id": eid, "name": name, "type": etype})

        for rel in extraction_result.get("relations", []):
            src = rel.get("source")
            tgt = rel.get("target")
            rtype = rel.get("type")
            ctx = rel.get("context", context_source)
            if src and tgt and rtype:
                rid = self.add_or_update_relation(src, tgt, rtype, context=ctx)
                if rid > 0:
                    saved_relations.append({"id": rid, "source": src, "target": tgt, "type": rtype})

        return {
            "entities_saved": saved_entities,
            "relations_saved": saved_relations
        }

# Singleton accessor
_kg_instance = None
def get_knowledge_graph() -> KnowledgeGraph:
    global _kg_instance
    if _kg_instance is None:
        _kg_instance = KnowledgeGraph()
    return _kg_instance
