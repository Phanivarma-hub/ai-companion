import os
import json
from pathlib import Path
from typing import Dict, Any, List
from personality.personality_validator import validate_personality

# Base directories
BACKEND_DIR = Path(__file__).resolve().parent.parent
BUILTIN_DIR = BACKEND_DIR / "personality" / "personalities"

# Sibling data dir: [WORKSPACE_ROOT]/data/personalities/custom
WORKSPACE_ROOT = BACKEND_DIR.parent
CUSTOM_DIR = WORKSPACE_ROOT / "data" / "personalities" / "custom"

def ensure_directories():
    """Ensures built-in and custom personality directories exist."""
    try:
        os.makedirs(BUILTIN_DIR, exist_ok=True)
        os.makedirs(CUSTOM_DIR, exist_ok=True)
    except Exception as e:
        print(f"[!] PersonalityLoader: Error creating directories: {e}")

def load_json_file(file_path: Path) -> Dict[str, Any]:
    """Loads and validates a single personality JSON file."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data
    except Exception as e:
        print(f"[!] PersonalityLoader: Error reading JSON file '{file_path}': {e}")
        return {}

def load_builtin_personalities() -> List[Dict[str, Any]]:
    """Loads all valid built-in personalities."""
    ensure_directories()
    results = []
    if not os.path.exists(BUILTIN_DIR):
        return results

    for file_name in os.listdir(BUILTIN_DIR):
        if file_name.endswith(".json"):
            file_path = BUILTIN_DIR / file_name
            data = load_json_file(file_path)
            if data:
                # Mark as builtin
                data["builtin"] = True
                # Validate
                is_valid, err = validate_personality(data)
                if is_valid:
                    results.append(data)
                else:
                    print(f"[!] PersonalityLoader: Builtin '{file_name}' validation failed: {err}")
    return results

def load_custom_personalities() -> List[Dict[str, Any]]:
    """Loads all valid custom personalities."""
    ensure_directories()
    results = []
    if not os.path.exists(CUSTOM_DIR):
        return results

    for file_name in os.listdir(CUSTOM_DIR):
        if file_name.endswith(".json"):
            file_path = CUSTOM_DIR / file_name
            data = load_json_file(file_path)
            if data:
                # Mark as NOT builtin
                data["builtin"] = False
                # Validate
                is_valid, err = validate_personality(data)
                if is_valid:
                    results.append(data)
                else:
                    print(f"[!] PersonalityLoader: Custom '{file_name}' validation failed: {err}")
    return results

def load_all_personalities() -> List[Dict[str, Any]]:
    """Loads all personalities, merging built-in and custom ones (no duplicates)."""
    builtins = load_builtin_personalities()
    customs = load_custom_personalities()
    
    # Store by ID to prevent duplicates. Built-ins take priority
    merged = {}
    for p in builtins:
        merged[p["id"]] = p
        
    for p in customs:
        # Custom personality cannot hijack built-in ID
        if p["id"] not in merged:
            merged[p["id"]] = p
        else:
            print(f"[!] PersonalityLoader: Collision detected. Custom personality ID '{p['id']}' conflicts with built-in. Ignored.")
            
    return list(merged.values())
