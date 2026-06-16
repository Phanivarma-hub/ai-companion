import os
import re
from pathlib import Path

# Resolve base dir of backend/
BASE_DIR = Path(__file__).resolve().parent
SAFE_ROOT = Path.home().resolve()

def validate_path(user_path: str) -> Path:
    """
    Validates and resolves a path.
    Supports relative paths (resolved relative to user's home directory) and absolute paths.
    Allows accessing files outside the project directory, enforcing only critical OS blocks (e.g. system32).
    """
    if not user_path:
        raise ValueError("Path cannot be empty.")

    # Standardize separators to prevent escaping
    cleaned = user_path.replace("\\", "/")

    # Detect explicit attempts to access system32
    lower_cleaned = cleaned.lower()
    blocked_patterns = ["system32"]
    for pattern in blocked_patterns:
        if pattern in lower_cleaned:
            raise ValueError(f"Security Access Denied: Reference to system folder '{pattern}' is blocked.")

    target_path = Path(cleaned)

    # Resolve absolute vs relative paths
    if target_path.is_absolute():
        resolved_path = target_path.resolve()
    else:
        resolved_path = (SAFE_ROOT / target_path).resolve()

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
