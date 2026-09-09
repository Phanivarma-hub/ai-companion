import os
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MEMORY_DIR = DATA_DIR / "memory"

def ensure_memory_dir():
    os.makedirs(MEMORY_DIR, exist_ok=True)

def read_json_file(filename: str, default_val: dict = None) -> dict:
    """Backwards-compatibility shim for reading legacy JSON files."""
    if default_val is None:
        default_val = {}
    ensure_memory_dir()
    file_path = MEMORY_DIR / filename
    if not os.path.exists(file_path):
        return default_val
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default_val

def write_json_file(filename: str, data: dict) -> bool:
    """Backwards-compatibility shim for writing legacy JSON files."""
    ensure_memory_dir()
    file_path = MEMORY_DIR / filename
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True
    except Exception:
        return False
