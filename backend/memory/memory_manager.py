import datetime
from memory.profile_manager import (
    get_profile, get_preferences, get_facts, get_summaries,
    save_profile, save_preferences, save_facts, save_summaries
)
from memory.memory_classifier import classify_message_for_memory

def save_core_memory(category: str, key: str, value: str, importance: int = 5) -> dict:
    """
    Saves a memory item explicitly.
    Updates facts.json, and also updates profile.json/preferences.json if appropriate.
    """
    # 1. Update facts.json
    facts_data = get_facts()
    if "facts" not in facts_data or not isinstance(facts_data["facts"], list):
        facts_data["facts"] = []
    
    # Remove old fact with the same key
    facts_data["facts"] = [f for f in facts_data["facts"] if f.get("key") != key]
    
    facts_data["facts"].append({
        "category": category,
        "key": key,
        "value": value,
        "importance": importance,
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    save_facts(facts_data)
    
    # 2. Category specific updates
    if category == "preference":
        prefs = get_preferences()
        prefs[key] = value
        save_preferences(prefs)
        
    if category in ["identity", "goal"]:
        prof = get_profile()
        prof[key] = value
        save_profile(prof)
        
    # 3. Regenerate summaries.json concisely
    update_summaries_from_facts()
    
    return {
        "success": True,
        "message": f"Memory saved: {key} = {value} (Category: {category}, Importance: {importance})"
    }

def update_summaries_from_facts():
    """Compiles a list of key summary strings based on facts and stores in summaries.json."""
    facts_data = get_facts()
    facts_list = facts_data.get("facts", [])
    
    # Sort by importance descending
    sorted_facts = sorted(facts_list, key=lambda x: x.get("importance", 5), reverse=True)
    
    summary_strings = []
    for f in sorted_facts:
        category_label = f.get("category", "fact")
        val = f.get("value", "")
        # Generate clean sentence
        if category_label == "preference":
            summary_strings.append(f"Prefers {val}")
        elif category_label == "goal":
            summary_strings.append(f"Goal is {val}")
        elif category_label == "project":
            summary_strings.append(f"Working on {val}")
        else:
            summary_strings.append(val)
            
    save_summaries({"summaries": summary_strings[:20]}) # Keep to top 20 memories to avoid context bloat

def retrieve_memory(query: str = "") -> dict:
    """
    Retrieves facts/memories matching a query.
    If query is empty, returns all memories sorted by importance.
    """
    facts_data = get_facts()
    facts_list = facts_data.get("facts", [])
    
    if not query:
        # Sort by importance descending
        sorted_facts = sorted(facts_list, key=lambda x: x.get("importance", 5), reverse=True)
        return {
            "success": True,
            "data": {"memories": sorted_facts}
        }
        
    # Simple query matching
    query_lower = query.lower()
    matches = []
    for f in facts_list:
        if (query_lower in f.get("key", "").lower() or 
            query_lower in f.get("value", "").lower() or 
            query_lower in f.get("category", "").lower()):
            matches.append(f)
            
    # Sort matches by importance
    matches = sorted(matches, key=lambda x: x.get("importance", 5), reverse=True)
    return {
        "success": True,
        "data": {"memories": matches}
    }

def get_memory_context() -> dict:
    """
    Returns a compact list of summary strings of user memories for dynamic injection.
    Only takes memories with importance >= 4 to keep context clean.
    """
    facts_data = get_facts()
    facts_list = facts_data.get("facts", [])
    
    # Filter by importance >= 4 and sort by importance descending
    filtered = [f for f in facts_list if f.get("importance", 5) >= 4]
    sorted_facts = sorted(filtered, key=lambda x: x.get("importance", 5), reverse=True)
    
    summary = []
    for f in sorted_facts:
        category = f.get("category", "fact")
        val = f.get("value", "")
        key = f.get("key", "").replace("_", " ")
        
        # Build concise context bullet point
        summary.append(f"User {category}: {key} is {val}")
        
    return {
        "summary": summary
    }

def process_incoming_message_for_memory(message: str) -> dict:
    """
    Called automatically on finalized messages to run memory classification in background.
    """
    classification = classify_message_for_memory(message)
    if classification.get("save"):
        category = classification.get("category", "fact")
        key = classification.get("key", "")
        value = classification.get("value", "")
        importance = classification.get("importance", 5)
        
        if key and value:
            save_core_memory(category, key, value, importance)
            return {
                "saved": True,
                "category": category,
                "key": key,
                "value": value,
                "importance": importance
            }
            
    return {"saved": False}
