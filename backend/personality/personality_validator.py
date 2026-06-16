import re
from typing import Dict, Any, Tuple

REQUIRED_FIELDS = ["id", "name", "system_prompt", "rules", "voice"]
ALLOWED_VOICES = {"Aoede", "Puck"}

def validate_personality(data: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Validates a personality dictionary.
    Returns:
        (is_valid: bool, error_message: str)
    """
    if not isinstance(data, dict):
        return False, "Personality data must be a dictionary."

    # 1. Check all required fields are present
    for field in REQUIRED_FIELDS:
        if field not in data:
            return False, f"Missing required field: '{field}'"
        if not isinstance(data[field], str):
            return False, f"Field '{field}' must be a string."
        if not data[field].strip():
            return False, f"Field '{field}' cannot be empty."

    # 2. Validate ID format (alphanumeric, dashes, underscores only)
    pid = data["id"].strip()
    if not re.match(r"^[a-zA-Z0-9_-]+$", pid):
        return False, f"Personality ID '{pid}' contains invalid characters. Only alphanumeric characters, dashes, and underscores are allowed."

    # 3. Validate supported voices
    voice = data["voice"].strip()
    if voice not in ALLOWED_VOICES:
        return False, f"Voice '{voice}' is not supported. Supported voices: {', '.join(sorted(ALLOWED_VOICES))}"

    # 4. Optional fields checks if present
    if "tags" in data:
        if not isinstance(data["tags"], list):
            return False, "Field 'tags' must be a list of strings."
        for tag in data["tags"]:
            if not isinstance(tag, str):
                return False, "Each tag in 'tags' list must be a string."

    return True, ""
