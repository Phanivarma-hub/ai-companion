import os
import re
from pathlib import Path

# Resolve base dir of backend/
BASE_DIR = Path(__file__).resolve().parent
SAFE_ROOT = (BASE_DIR / "workspace").resolve()

def validate_path(user_path: str) -> Path:
    """
    Validates that a path resides strictly within SAFE_ROOT.
    Supports relative paths and absolute paths.
    Raises ValueError if path is outside the sandbox.
    """
    if not user_path:
        raise ValueError("Path cannot be empty.")

    # Standardize separators to prevent escaping
    cleaned = user_path.replace("\\", "/")

    # Detect explicit attempts to access forbidden Windows system locations
    lower_cleaned = cleaned.lower()
    blocked_patterns = [
        "system32", "syswow64", "windows/system", "windows/win.ini", 
        "boot.ini", "/etc/passwd", "/etc/shadow", "c:/windows", "d:/windows"
    ]
    for pattern in blocked_patterns:
        if pattern in lower_cleaned:
            raise ValueError(f"Security Access Denied: Reference to system folder '{pattern}' is blocked.")

    target_path = Path(cleaned)

    # Resolve absolute vs relative paths
    if target_path.is_absolute():
        resolved_path = target_path.resolve()
    else:
        resolved_path = (SAFE_ROOT / target_path).resolve()

    # Verify that the resolved path is inside SAFE_ROOT
    try:
        # Use commonpath to check if SAFE_ROOT is the parent folder
        common = os.path.commonpath([str(SAFE_ROOT), str(resolved_path)])
        # Check that common matches SAFE_ROOT exactly, ensuring resolved_path is inside it
        if os.path.normpath(common) != os.path.normpath(str(SAFE_ROOT)):
            raise ValueError("Security Access Denied: Path escapes sandbox boundary.")
    except Exception as e:
        if isinstance(e, ValueError):
            raise e
        raise ValueError("Security Access Denied: Invalid path resolution.")

    return resolved_path

def sanitize_filename(filename: str) -> str:
    """
    Sanitizes a single filename by stripping out directory separators and illegal characters.
    """
    # Remove directory traversal and standard illegal chars
    cleaned = re.sub(r'[\\/*?:"<>|]', "", filename)
    # Strip leading/trailing whitespaces and dots
    cleaned = cleaned.strip(". ")
    return cleaned
