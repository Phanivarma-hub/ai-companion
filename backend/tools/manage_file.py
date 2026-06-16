import os
import shutil
from typing import Dict, Any, Optional
from security import validate_path

def manage_file(operation: str, source: str, destination: Optional[str] = None) -> Dict[str, Any]:
    """
    Manages filesystem entries: copy, move, or delete files/folders inside the sandbox workspace.
    """
    if not operation:
        return {"success": False, "message": "Operation (copy, move, delete) is required.", "data": {}}
    if not source:
        return {"success": False, "message": "Source path is required.", "data": {}}

    op = operation.lower().strip()
    if op not in ["copy", "move", "delete"]:
        return {"success": False, "message": f"Unsupported operation: '{operation}'", "data": {}}

    try:
        resolved_source = validate_path(source)
        if not resolved_source.exists():
            return {"success": False, "message": f"Source path does not exist: '{source}'", "data": {}}

        if op == "delete":
            if resolved_source.is_dir():
                shutil.rmtree(resolved_source)
                msg = f"Successfully deleted directory: '{source}'"
            else:
                os.remove(resolved_source)
                msg = f"Successfully deleted file: '{source}'"
            return {
                "success": True,
                "message": msg,
                "data": {"operation": "delete", "source": source}
            }

        # For copy and move, destination is required
        if not destination:
            return {"success": False, "message": "Destination path is required for copy/move operations.", "data": {}}

        resolved_dest = validate_path(destination)

        # Create destination parent folder if it doesn't exist
        os.makedirs(resolved_dest.parent, exist_ok=True)

        if op == "copy":
            if resolved_source.is_dir():
                shutil.copytree(resolved_source, resolved_dest, dirs_exist_ok=True)
                msg = f"Successfully copied directory from '{source}' to '{destination}'"
            else:
                shutil.copy2(resolved_source, resolved_dest)
                msg = f"Successfully copied file from '{source}' to '{destination}'"
        elif op == "move":
            shutil.move(str(resolved_source), str(resolved_dest))
            msg = f"Successfully moved from '{source}' to '{destination}'"

        return {
            "success": True,
            "message": msg,
            "data": {"operation": op, "source": source, "destination": destination}
        }
    except ValueError as se:
        return {"success": False, "message": str(se), "data": {}}
    except Exception as e:
        return {"success": False, "message": f"Failed to execute '{operation}': {str(e)}", "data": {}}
