import os
import time
from typing import Dict, Any, List
from pathlib import Path
from security import validate_path

def read_directory(path: str = ".") -> Dict[str, Any]:
    """
    Lists files and directories inside the specified path. Relative paths are resolved to the user's home directory.
    Returns metadata for each child item.
    """
    try:
        resolved_path = validate_path(path)
        
        if not resolved_path.exists():
            return {
                "success": False,
                "message": f"Directory does not exist: {path}",
                "data": {}
            }
            
        if not resolved_path.is_dir():
            return {
                "success": False,
                "message": f"Path is a file, not a directory: {path}",
                "data": {}
            }

        items: List[Dict[str, Any]] = []
        for entry in os.scandir(resolved_path):
            try:
                stats = entry.stat()
                is_directory = entry.is_dir()
                items.append({
                    "name": entry.name,
                    "is_directory": is_directory,
                    "size_bytes": stats.st_size if not is_directory else 0,
                    "modified_time": time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(stats.st_mtime))
                })
            except Exception:
                # Skip files we cannot access
                continue

        # Sort folders first, then files alphabetically
        items.sort(key=lambda x: (not x["is_directory"], x["name"].lower()))

        return {
            "success": True,
            "message": f"Listed {len(items)} items in '{path}'.",
            "data": {
                "path": path,
                "items": items
            }
        }
    except ValueError as se:
        return {"success": False, "message": str(se), "data": {}}
    except Exception as e:
        return {"success": False, "message": f"Error reading directory: {str(e)}", "data": {}}
