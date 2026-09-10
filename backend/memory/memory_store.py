import os
import json
import sys
from pathlib import Path

# Ensure backend directory is in sys.path to import config.path_utils
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.append(backend_dir)

from path_utils import get_data_dir, atomic_write_json

DATA_DIR = get_data_dir()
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
    return atomic_write_json(file_path, data)
