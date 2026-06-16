import os
from typing import Dict, Any
from security import validate_path

def write_file(path: str, content: str, append: bool = False) -> Dict[str, Any]:
    """
    Writes content to a text file inside the sandboxed workspace.
    Supports overwriting or appending content.
    """
    if not path:
        return {"success": False, "message": "File path is required.", "data": {}}
    if content is None:
        return {"success": False, "message": "Content is required.", "data": {}}

    try:
        resolved_path = validate_path(path)

        # Ensure parent directory exists
        os.makedirs(resolved_path.parent, exist_ok=True)

        mode = "a" if append else "w"
        # Write content with UTF-8 encoding
        with open(resolved_path, mode, encoding="utf-8") as f:
            f.write(content)

        action = "appended to" if append else "written to"
        return {
            "success": True,
            "message": f"Successfully {action} file '{path}'.",
            "data": {
                "path": path,
                "size_bytes": resolved_path.stat().st_size
            }
        }
    except ValueError as se:
        return {"success": False, "message": str(se), "data": {}}
    except Exception as e:
        return {"success": False, "message": f"Failed to write file: {str(e)}", "data": {}}
