import re
import struct
import json
from typing import List, Dict, Any, Optional
import sqlite_vec

from brain.brain_db import get_db
from brain.embedding_engine import get_text_embedding
from brain.knowledge_graph import get_knowledge_graph

def serialize_vector(vec: List[float]) -> bytes:
    """Serializes a float array to raw float32 bytes for sqlite-vec."""
    try:
        return sqlite_vec.serialize_float32(vec)
    except Exception:
        return struct.pack(f"{len(vec)}f", *vec)

def sanitize_fts_query(query: str) -> str:
    """
    Sanitizes user input into safe tokens for SQLite FTS5 queries.
    Strips special operators and quotes alphanumeric search tokens.
    """
    tokens = re.findall(r'\b[A-Za-z0-9_]+\b', query)
    if not tokens:
        return '""'
    # Join tokens with OR or AND
    return " OR ".join(f'"{t}"' for t in tokens)

class RetrievalEngine:
    def __init__(self):
        self.db = get_db()
        self.kg = get_knowledge_graph()

    def search_memories(
        self,
        query: str,
        category: Optional[str] = None,
        min_importance: int = 1,
        limit: int = 10,
        k: int = 60
    ) -> List[Dict[str, Any]]:
        """
        Executes hybrid search (Vector + FTS5) on the memories table using RRF scoring.
        """
        conn = self.db.get_connection()
        cur = conn.cursor()
        
        vec_ranks = {}   # id -> rank (1-based)
        fts_ranks = {}   # id -> rank (1-based)
        
        # 1. Vector Search
        query_vec = get_text_embedding(query)
        if query_vec:
            try:
                query_blob = serialize_vector(query_vec)
                cur.execute("""
                    SELECT id, distance
                    FROM memories_vec
                    WHERE embedding MATCH ?
                    ORDER BY distance ASC
                    LIMIT 30
                """, (query_blob,))
                for rank, row in enumerate(cur.fetchall(), start=1):
                    vec_ranks[row["id"]] = rank
            except Exception as e:
                print(f"[!] Memory vector search error: {e}")

        # 2. FTS5 Keyword Search
        fts_query = sanitize_fts_query(query)
        if fts_query != '""':
            try:
                cur.execute("""
                    SELECT rowid AS id, rank
                    FROM memories_fts
                    WHERE memories_fts MATCH ?
                    ORDER BY rank ASC
                    LIMIT 30
                """, (fts_query,))
                for rank, row in enumerate(cur.fetchall(), start=1):
                    fts_ranks[row["id"]] = rank
            except Exception as e:
                print(f"[!] Memory FTS search error: {e}")

        # 3. Reciprocal Rank Fusion
        candidate_ids = set(vec_ranks.keys()).union(set(fts_ranks.keys()))
        if not candidate_ids:
            # Fallback to simple LIKE query if neither vector nor FTS returned results
            like_term = f"%{query.strip()}%"
            cur.execute("""
                SELECT id, category, key, value, importance, created_at, updated_at
                FROM memories
                WHERE (key LIKE ? OR value LIKE ?)
                  AND importance >= ?
                ORDER BY importance DESC, updated_at DESC
                LIMIT ?
            """, (like_term, like_term, min_importance, limit))
            return [dict(r) for r in cur.fetchall()]

        rrf_scores = {}
        for mid in candidate_ids:
            v_rank = vec_ranks.get(mid, 9999)
            f_rank = fts_ranks.get(mid, 9999)
            score = (1.0 / (k + v_rank) if mid in vec_ranks else 0.0) + \
                    (1.0 / (k + f_rank) if mid in fts_ranks else 0.0)
            rrf_scores[mid] = score

        # 4. Fetch details and filter
        placeholders = ",".join("?" for _ in candidate_ids)
        sql = f"""
            SELECT id, category, key, value, importance, tags, entity_ids, created_at, updated_at
            FROM memories
            WHERE id IN ({placeholders}) AND importance >= ?
        """
        params = list(candidate_ids) + [min_importance]
        if category:
            sql += " AND category = ?"
            params.append(category)

        cur.execute(sql, params)
        rows = cur.fetchall()

        results = []
        for r in rows:
            item = dict(r)
            item["rrf_score"] = rrf_scores.get(item["id"], 0.0)
            results.append(item)

        results.sort(key=lambda x: x["rrf_score"], reverse=True)
        return results[:limit]

    def search_notes(
        self,
        query: str,
        category: Optional[str] = None,
        limit: int = 10,
        k: int = 60
    ) -> List[Dict[str, Any]]:
        """
        Executes hybrid search (Vector + FTS5) on the notes table using RRF scoring.
        """
        conn = self.db.get_connection()
        cur = conn.cursor()
        
        vec_ranks = {}
        fts_ranks = {}
        
        # 1. Vector Search
        query_vec = get_text_embedding(query)
        if query_vec:
            try:
                query_blob = serialize_vector(query_vec)
                cur.execute("""
                    SELECT id, distance
                    FROM notes_vec
                    WHERE embedding MATCH ?
                    ORDER BY distance ASC
                    LIMIT 30
                """, (query_blob,))
                for rank, row in enumerate(cur.fetchall(), start=1):
                    vec_ranks[row["id"]] = rank
            except Exception as e:
                print(f"[!] Notes vector search error: {e}")

        # 2. FTS5 Search
        fts_query = sanitize_fts_query(query)
        if fts_query != '""':
            try:
                cur.execute("""
                    SELECT rowid AS id, rank
                    FROM notes_fts
                    WHERE notes_fts MATCH ?
                    ORDER BY rank ASC
                    LIMIT 30
                """, (fts_query,))
                for rank, row in enumerate(cur.fetchall(), start=1):
                    fts_ranks[row["id"]] = rank
            except Exception as e:
                print(f"[!] Notes FTS search error: {e}")

        # 3. Reciprocal Rank Fusion
        candidate_ids = set(vec_ranks.keys()).union(set(fts_ranks.keys()))
        if not candidate_ids:
            like_term = f"%{query.strip()}%"
            cur.execute("""
                SELECT id, title, content, category, tags, pinned, created_at, updated_at
                FROM notes
                WHERE (title LIKE ? OR content LIKE ?) AND archived = 0
                ORDER BY pinned DESC, updated_at DESC
                LIMIT ?
            """, (like_term, like_term, limit))
            return [dict(r) for r in cur.fetchall()]

        rrf_scores = {}
        for nid in candidate_ids:
            score = (1.0 / (k + vec_ranks.get(nid, 9999)) if nid in vec_ranks else 0.0) + \
                    (1.0 / (k + fts_ranks.get(nid, 9999)) if nid in fts_ranks else 0.0)
            rrf_scores[nid] = score

        # 4. Fetch details
        placeholders = ",".join("?" for _ in candidate_ids)
        sql = f"""
            SELECT id, title, content, category, tags, entity_ids, pinned, created_at, updated_at
            FROM notes
            WHERE id IN ({placeholders}) AND archived = 0
        """
        params = list(candidate_ids)
        if category:
            sql += " AND category = ?"
            params.append(category)

        cur.execute(sql, params)
        rows = cur.fetchall()

        results = []
        for r in rows:
            item = dict(r)
            item["rrf_score"] = rrf_scores.get(item["id"], 0.0)
            results.append(item)

        results.sort(key=lambda x: (x.get("pinned", 0), x["rrf_score"]), reverse=True)
        return results[:limit]

    def search_all(self, query: str, limit: int = 10) -> Dict[str, Any]:
        """
        Unified search across all three brain pillars: Memories, Notes, and Knowledge Graph Entities.
        """
        memories = self.search_memories(query, limit=limit)
        notes = self.search_notes(query, limit=limit)
        entities = self.kg.search_entities(query, limit=limit)

        return {
            "query": query,
            "memories": memories,
            "notes": notes,
            "entities": entities
        }

_retrieval_instance = None
def get_retrieval_engine() -> RetrievalEngine:
    global _retrieval_instance
    if _retrieval_instance is None:
        _retrieval_instance = RetrievalEngine()
    return _retrieval_instance
