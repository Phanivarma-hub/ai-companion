import os
import sys
import json
import tempfile
import shutil
from pathlib import Path

def get_app_data_dir() -> Path:
    """
    Returns the OS-specific application data directory for MEIKO.
    Windows: %LOCALAPPDATA%/MEIKO
    macOS: ~/Library/Application Support/MEIKO
    Linux: ~/.local/share/MEIKO
    """
    app_name = "MEIKO"
    
    if sys.platform == "win32":
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            return Path(local_app_data) / app_name
        else:
            return Path.home() / "AppData" / "Local" / app_name
    elif sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / app_name
    else:
        # Linux and other Unix-like OS
        xdg_data_home = os.environ.get("XDG_DATA_HOME")
        if xdg_data_home:
            return Path(xdg_data_home) / app_name
        else:
            return Path.home() / ".local" / "share" / app_name

def get_data_dir() -> Path:
    """
    Returns the centralized MEIKO data directory.
    Creates it if it doesn't exist.
    """
    data_dir = get_app_data_dir()
    os.makedirs(data_dir, exist_ok=True)
    return data_dir

def atomic_write_json(file_path: Path, data: dict, indent: int = 2) -> bool:
    """
    Safely writes JSON data to a file atomically to prevent corruption.
    """
    try:
        # Create parent directories if they don't exist
        os.makedirs(file_path.parent, exist_ok=True)
        
        # Write to a temporary file first
        fd, temp_path = tempfile.mkstemp(dir=file_path.parent, prefix="tmp_", suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=indent, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno()) # Ensure it's written to disk
            
        # Atomically replace the target file
        shutil.move(temp_path, str(file_path))
        return True
    except Exception as e:
        print(f"Error in atomic_write_json: {e}")
        # Clean up temp file on failure if it exists
        if 'temp_path' in locals() and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception:
                pass
        return False

def migrate_repository_data():
    """
    Migrates existing data from the legacy backend/data folder to the new OS-specific application data directory.
    This ensures personal data is moved out of the Git repository securely.
    """
    new_data_dir = get_data_dir()
    
    # Locate old repository data dir
    backend_dir = Path(__file__).resolve().parent
    old_data_dir = backend_dir / "data"
    
    # If old data dir doesn't exist or is empty, nothing to do
    if not old_data_dir.exists() or not any(old_data_dir.iterdir()):
        return

    # Check if new data dir has already been initialized with data
    # (e.g. brain.db exists). If so, we assume migration already happened or this is a fresh setup with existing local data.
    # To be safe, we won't overwrite existing private memory.
    if (new_data_dir / "brain.db").exists() or (new_data_dir / "memory" / "facts.json").exists():
        print("[*] Private memory store already exists. Skipping repository data migration to avoid overwriting.")
        return
        
    print(f"[*] Migrating legacy data from {old_data_dir} to {new_data_dir}...")
    try:
        # Copy everything from old_data_dir to new_data_dir recursively
        for item in old_data_dir.iterdir():
            dest = new_data_dir / item.name
            if item.is_dir():
                shutil.copytree(item, dest, dirs_exist_ok=True)
            else:
                shutil.copy2(item, dest)
        print("[OK] Data migration completed successfully.")
    except Exception as e:
        print(f"[!] Error migrating data: {e}")

def get_meiko_data_dir() -> Path:
    """Canonical alias for get_data_dir() returning %LOCALAPPDATA%/MEIKO."""
    return get_data_dir()

def get_browser_data_dir() -> Path:
    """
    Returns the persistent browser profile directory in %LOCALAPPDATA%/MEIKO/browser-data.
    Preserves cookies, session credentials, and local storage across companion restarts.
    """
    browser_dir = get_data_dir() / "browser-data"
    os.makedirs(browser_dir, exist_ok=True)
    return browser_dir

def get_bundled_chromium_path():
    """
    Resolves the bundled Chromium browser executable when running in packaged Electron mode,
    or returns None in development to allow Playwright to use its standard discovery.

    Directory hierarchy in packaged Electron:
    resources/
        meiko-backend/meiko-backend.exe
        playwright/chromium/chrome.exe (or chrome-win64/chrome.exe)
    """
    # 1. Check explicit environment override
    env_chromium = os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE")
    if env_chromium and os.path.exists(env_chromium):
        return Path(env_chromium)

    # 2. In packaged mode (PyInstaller), check relative to resources folder
    if getattr(sys, "frozen", False):
        exe_path = Path(sys.executable).resolve()
        # meiko-backend.exe is in resources/meiko-backend/
        resources_dir = exe_path.parent.parent
        candidates = [
            resources_dir / "playwright" / "chromium" / "chrome.exe",
            resources_dir / "playwright" / "chromium" / "chrome-win64" / "chrome.exe",
            resources_dir / "playwright" / "chrome-win64" / "chrome.exe",
        ]
        for candidate in candidates:
            if candidate.exists():
                return candidate

    return None

