import json
from typing import List, Dict, Any
from memory.memory_classifier import call_gemini_api

RERANK_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "ranked_items": {
            "type": "ARRAY",
            "description": "Evaluated relevance scores for the candidate items.",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "id": {"type": "INTEGER", "description": "Candidate ID"},
                    "relevance_score": {"type": "NUMBER", "description": "Relevance score from 0.0 (irrelevant) to 10.0 (perfect match)"},
                    "reason": {"type": "STRING", "description": "Brief rationale for score"}
                },
                "required": ["id", "relevance_score"]
            }
        }
    },
    "required": ["ranked_items"]
}

RERANK_SYSTEM_INSTRUCTION = (
    "You are a precision relevance scoring model for an AI assistant's memory retrieval system.\n"
    "Given a user query and a list of candidate memory/note items, rate the semantic and contextual "
    "relevance of each candidate to the query on a strict 0.0 to 10.0 scale.\n"
    "Prioritize direct answers, user preferences, and specific project context."
)

def rerank_results(query: str, items: List[Dict[str, Any]], top_k: int = 5) -> List[Dict[str, Any]]:
    """
    Reranks search result candidates using Gemini Flash structured relevance scoring.
    Falls back safely to input list if candidate count is small or API call fails.
    """
    if not items or len(items) <= 3:
        return items[:top_k]

    # Limit candidates sent to LLM to top 12 to conserve latency and token budget
    candidates = items[:12]
    
    formatted_candidates = []
    for c in candidates:
        cid = c.get("id")
        text = c.get("value") or c.get("content") or c.get("title") or ""
        snippet = text[:250].replace("\n", " ")
        category = c.get("category", "")
        formatted_candidates.append(f"ID {cid} [{category}]: {snippet}")

    prompt = (
        f"Query: \"{query}\"\n\n"
        "Candidate Items:\n" + "\n".join(formatted_candidates)
    )

    try:
        raw_res = call_gemini_api(
            prompt=prompt,
            system_instruction=RERANK_SYSTEM_INSTRUCTION,
            response_schema=RERANK_SCHEMA
        )
        data = json.loads(raw_res)
        scores_map = {item["id"]: item["relevance_score"] for item in data.get("ranked_items", [])}

        for item in candidates:
            item["rerank_score"] = scores_map.get(item["id"], item.get("rrf_score", 0.0) * 10)

        candidates.sort(key=lambda x: x.get("rerank_score", 0.0), reverse=True)
        return candidates[:top_k]
    except Exception as e:
        print(f"[!] Reranker failed ({e}). Using original RRF ranking.")
        return items[:top_k]
