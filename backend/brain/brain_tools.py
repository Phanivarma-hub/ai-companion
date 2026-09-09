from typing import Dict, Any, List
from brain.retrieval_engine import get_retrieval_engine
from brain.knowledge_graph import get_knowledge_graph
from notes.note_manager import get_related_notes as mgr_get_related_notes
from notes.reminder_tools import snooze_reminder as mgr_snooze_reminder

def search_knowledge(query: str, limit: int = 10) -> Dict[str, Any]:
    """
    Performs deep hybrid search (vector + keyword + knowledge graph) across all stored memories, notes, and entities.
    """
    if not query or not query.strip():
        return {
            "success": False,
            "message": "A search query is required.",
            "data": {}
        }
        
    engine = get_retrieval_engine()
    results = engine.search_all(query=query.strip(), limit=limit)
    
    total_found = len(results.get("memories", [])) + len(results.get("notes", [])) + len(results.get("entities", []))
    
    return {
        "success": True,
        "message": f"Found {total_found} knowledge item(s) matching '{query}'.",
        "data": results
    }

def get_entity_info(name: str) -> Dict[str, Any]:
    """
    Retrieves knowledge graph details, relationships, and connections for a specific entity (person, project, tool, concept).
    """
    if not name or not name.strip():
        return {
            "success": False,
            "message": "Entity name is required.",
            "data": {}
        }
        
    kg = get_knowledge_graph()
    entity = kg.get_entity(name.strip())
    
    if not entity:
        return {
            "success": False,
            "message": f"Entity '{name}' not found in knowledge graph.",
            "data": {}
        }
        
    return {
        "success": True,
        "message": f"Retrieved knowledge graph entity '{entity.get('name')}'.",
        "data": entity
    }

def get_related_notes_tool(note_id: int, limit: int = 5) -> Dict[str, Any]:
    """
    Finds semantically related notes using vector similarity.
    """
    try:
        related = mgr_get_related_notes(note_id=int(note_id), limit=limit)
        return {
            "success": True,
            "message": f"Found {len(related)} related note(s).",
            "data": {"related_notes": related}
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Failed to retrieve related notes: {str(e)}",
            "data": {}
        }

def snooze_reminder_tool(id: str, minutes: int = 15) -> Dict[str, Any]:
    """
    Snoozes an active reminder by N minutes.
    """
    return mgr_snooze_reminder(id=id, minutes=minutes)
