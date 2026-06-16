import os
from typing import Dict, Any
from security import validate_path

MAX_FILE_SIZE = 1 * 1024 * 1024  # 1MB in bytes

def read_file(path: str) -> Dict[str, Any]:
    """
    Reads a text file inside the sandboxed workspace.
    Rejects files larger than 1MB and rejects binary files.
    """
    if not path:
        return {"success": False, "message": "File path is required.", "data": {}}

    try:
        resolved_path = validate_path(path)

        if not resolved_path.exists():
            return {"success": False, "message": f"File does not exist: '{path}'", "data": {}}

        if not resolved_path.is_file():
            return {"success": False, "message": f"Path is not a file: '{path}'", "data": {}}

        # Size check
        file_size = resolved_path.stat().st_size
        if file_size > MAX_FILE_SIZE:
            return {
                "success": False,
                "message": f"Security Check Failed: File size ({file_size} bytes) exceeds the maximum limit of 1MB.",
                "data": {}
            }

        # Read bytes first to check for binary characteristics
        with open(resolved_path, "rb") as f:
            raw_bytes = f.read()

        # Binary check: Look for null byte
        if b"\x00" in raw_bytes:
            return {
                "success": False,
                "message": "Security Check Failed: Binary file detected. Only text files can be read.",
                "data": {}
            }

        # UTF-8 decoding validation
        try:
            content = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            return {
                "success": False,
                "message": "Security Check Failed: File is not valid UTF-8 text.",
                "data": {}
            }

        return {
            "success": True,
            "message": f"Successfully read file '{path}'.",
            "data": {
                "path": path,
                "content": content,
                "size_bytes": file_size
            }
        }
    except ValueError as se:
        return {"success": False, "message": str(se), "data": {}}
    except Exception as e:
        return {"success": False, "message": f"Failed to read file: {str(e)}", "data": {}}
