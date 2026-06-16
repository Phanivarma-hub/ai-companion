import os
import sys

# Adjust sys.path to find packages in backend/
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)

# Add backend/config to sys.path to avoid clashing with the config.py filename
config_dir = os.path.join(current_dir, "config")
if config_dir not in sys.path:
    sys.path.append(config_dir)

from config_manager import config_manager

# Expose BASE_DIR in case any other scripts dynamically build paths on it
BASE_DIR = current_dir

def get_serper_api_key() -> str:
    """Returns the Serper API key from ConfigManager."""
    return config_manager.get("serper_api_key") or ""

def get_gemini_api_key() -> str:
    """Returns the Gemini API key from ConfigManager."""
    return config_manager.get("gemini_api_key") or ""
