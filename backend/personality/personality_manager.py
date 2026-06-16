import os
import json
from pathlib import Path
from typing import Dict, Any, List, Tuple
from personality.personality_loader import load_all_personalities, CUSTOM_DIR, load_builtin_personalities, load_custom_personalities
from personality.personality_validator import validate_personality

def list_personalities() -> List[Dict[str, Any]]:
    """Returns a list of all merged personalities."""
    return load_all_personalities()

def get_personality(pid: str) -> Dict[str, Any]:
    """Retrieves a personality by ID."""
    all_p = load_all_personalities()
    for p in all_p:
        if p["id"] == pid:
            return p
    return {}

def get_active_personality() -> Dict[str, Any]:
    """
    Returns the active personality.
    Defaults to Meiko if not set or not found.
    """
    from config import config_manager
    active_id = config_manager.get("active_personality") or "meiko"
    p = get_personality(active_id)
    if not p:
        # Direct fallback
        p = get_personality("meiko")
    return p

def set_active_personality(pid: str) -> Tuple[bool, str]:
    """Sets active personality by ID and saves config settings."""
    from config import config_manager
    p = get_personality(pid)
    if not p:
        return False, f"Personality '{pid}' not found."

    config_manager.set("active_personality", pid)
    success = config_manager.save()
    if not success:
        return False, "Failed to save active personality configuration."
    return True, ""

def create_personality(data: Dict[str, Any]) -> Tuple[bool, str]:
    """Validates and creates a new custom personality JSON file."""
    is_valid, err = validate_personality(data)
    if not is_valid:
        return False, err

    pid = data["id"].strip()

    # Prevent hijacking builtins
    builtins = load_builtin_personalities()
    if any(p["id"] == pid for p in builtins):
        return False, f"Personality ID '{pid}' conflicts with a built-in personality."

    # Prevent duplicates in customs
    customs = load_custom_personalities()
    if any(p["id"] == pid for p in customs):
        return False, f"Personality ID '{pid}' already exists."

    # Force builtin flag to False
    data["builtin"] = False
    file_path = CUSTOM_DIR / f"{pid}.json"

    try:
        os.makedirs(CUSTOM_DIR, exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True, ""
    except Exception as e:
        return False, f"Failed to write personality configuration: {str(e)}"

def update_personality(pid: str, data: Dict[str, Any]) -> Tuple[bool, str]:
    """Validates and updates an existing custom personality JSON file."""
    # Prevent modifying builtins
    builtins = load_builtin_personalities()
    if any(p["id"] == pid for p in builtins):
        return False, "Built-in personalities cannot be modified."

    is_valid, err = validate_personality(data)
    if not is_valid:
        return False, err

    # Verify custom file exists
    file_path = CUSTOM_DIR / f"{pid}.json"
    if not os.path.exists(file_path):
        return False, f"Custom personality '{pid}' does not exist."

    # Force builtin flag to False
    data["builtin"] = False

    try:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True, ""
    except Exception as e:
        return False, f"Failed to update personality configuration: {str(e)}"

def delete_personality(pid: str) -> Tuple[bool, str]:
    """Deletes custom personality and resets active settings to Meiko if active was deleted."""
    # Prevent deleting builtins
    builtins = load_builtin_personalities()
    if any(p["id"] == pid for p in builtins):
        return False, "Built-in personalities cannot be deleted."

    file_path = CUSTOM_DIR / f"{pid}.json"
    if not os.path.exists(file_path):
        return False, f"Custom personality '{pid}' does not exist."

    try:
        os.remove(file_path)

        # Check if the deleted personality was active
        from config import config_manager
        active_id = config_manager.get("active_personality")
        if active_id == pid:
            set_active_personality("meiko")

        return True, ""
    except Exception as e:
        return False, f"Failed to delete personality: {str(e)}"

def build_active_prompt() -> str:
    """
    Builds the active personality prompt dynamically by combining
    system prompt, rules, and user memory context.
    """
    from memory.memory_manager import get_memory_context
    active_personality = get_active_personality()
    memory_data = get_memory_context()
    
    summary = memory_data.get("summary", [])
    if summary:
        memory_context_str = "\n".join([f"- {m}" for m in summary])
    else:
        memory_context_str = "No stored memories."
        
    import datetime
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
    final_prompt = (
        f"{active_personality.get('system_prompt', '')}\n\n"
        f"{active_personality.get('rules', '')}\n\n"
        f"Current system date and time: {now_str}\n\n"
        f"User Memory:\n{memory_context_str}\n"
    )
    return final_prompt
