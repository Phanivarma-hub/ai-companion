import os
from typing import Dict, Any
from security import validate_path

def create_folder(path: str) -> Dict[str, Any]:
    """
    Creates a folder (and any necessary parent folders recursively) within the sandboxed workspace.
    """
    if not path:
        return {"success": False, "message": "Folder path is required.", "data": {}}

    try:
        resolved_path = validate_path(path)
        
        # If folder already exists, notify user
        if resolved_path.exists():
            if resolved_path.is_dir():
                return {
                    "success": True,
                    "message": f"Folder already exists: '{path}'",
                    "data": {"path": path, "already_exists": True}
                }
            else:
                return {
                    "success": False,
                    "message": f"A file already exists at path: '{path}'",
                    "data": {}
                }

        # Create directories recursively
        os.makedirs(resolved_path, exist_ok=True)

        return {
            "success": True,
            "message": f"Successfully created folder: '{path}'",
            "data": {"path": path, "created": True}
        }
    except ValueError as se:
        return {"success": False, "message": str(se), "data": {}}
    except Exception as e:
        return {"success": False, "message": f"Failed to create folder: {str(e)}", "data": {}}
