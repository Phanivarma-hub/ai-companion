import os
import subprocess
from typing import Dict, Any

# Whitelist of allowed application names and their executable names/common paths
APP_WHITELIST = {

    # =========================
    # Browsers
    # =========================

    "chrome": {
        "commands": ["chrome"],
        "fallbacks": [
            "C:/Program Files/Google/Chrome/Application/chrome.exe",
            "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"
        ]
    },

    "edge": {
        "commands": ["msedge"],
        "fallbacks": [
            "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
            "C:/Program Files/Microsoft/Edge/Application/msedge.exe"
        ]
    },

    "firefox": {
        "commands": ["firefox"],
        "fallbacks": [
            "C:/Program Files/Mozilla Firefox/firefox.exe"
        ]
    },

    # =========================
    # Code Editors
    # =========================

    "vscode": {
        "commands": ["code"],
        "fallbacks": [
            "{USERPROFILE}/AppData/Local/Programs/Microsoft VS Code/Code.exe",
            "C:/Program Files/Microsoft VS Code/Code.exe"
        ]
    },

    "code": {
        "commands": ["code"],
        "fallbacks": [
            "{USERPROFILE}/AppData/Local/Programs/Microsoft VS Code/Code.exe",
            "C:/Program Files/Microsoft VS Code/Code.exe"
        ]
    },

    "cursor": {
        "commands": ["cursor"],
        "fallbacks": [
            "{USERPROFILE}/AppData/Local/Programs/Cursor/Cursor.exe"
        ]
    },

    "pycharm": {
        "commands": ["pycharm64"],
        "fallbacks": [
            "C:/Program Files/JetBrains/PyCharm Community Edition/bin/pycharm64.exe",
            "C:/Program Files/JetBrains/PyCharm/bin/pycharm64.exe"
        ]
    },

    # =========================
    # Terminals
    # =========================

    "cmd": {
        "commands": ["cmd"],
        "fallbacks": [
            "C:/Windows/System32/cmd.exe"
        ]
    },

    "powershell": {
        "commands": ["powershell"],
        "fallbacks": [
            "C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"
        ]
    },

    "windows_terminal": {
        "commands": ["wt"],
        "fallbacks": [
            "{USERPROFILE}/AppData/Local/Microsoft/WindowsApps/wt.exe"
        ]
    },

    # =========================
    # File Management
    # =========================

    "explorer": {
        "commands": ["explorer"],
        "fallbacks": [
            "C:/Windows/explorer.exe"
        ]
    },

    "notepad": {
        "commands": ["notepad"],
        "fallbacks": [
            "C:/Windows/notepad.exe",
            "C:/Windows/System32/notepad.exe"
        ]
    },

    "notepad++": {
        "commands": ["notepad++"],
        "fallbacks": [
            "C:/Program Files/Notepad++/notepad++.exe"
        ]
    },

    # =========================
    # Media & Communication
    # =========================

    "discord": {
        "commands": ["discord"],
        "fallbacks": [
            "{USERPROFILE}/AppData/Local/Discord/Update.exe"
        ]
    },

    "spotify": {
        "commands": ["spotify"],
        "fallbacks": [
            "{USERPROFILE}/AppData/Roaming/Spotify/Spotify.exe"
        ]
    },

    "vlc": {
        "commands": ["vlc"],
        "fallbacks": [
            "C:/Program Files/VideoLAN/VLC/vlc.exe"
        ]
    },

    # =========================
    # Productivity
    # =========================

    "obsidian": {
        "commands": ["obsidian"],
        "fallbacks": [
            "{USERPROFILE}/AppData/Local/Obsidian/Obsidian.exe"
        ]
    },

    "steam": {
        "commands": ["steam"],
        "fallbacks": [
            "C:/Program Files (x86)/Steam/steam.exe"
        ]
    },

    "task_manager": {
        "commands": ["taskmgr"],
        "fallbacks": [
            "C:/Windows/System32/Taskmgr.exe"
        ]
    },

    "calculator": {
        "commands": ["calc"],
        "fallbacks": [
            "C:/Windows/System32/calc.exe"
        ]
    },

    "paint": {
        "commands": ["mspaint"],
        "fallbacks": [
            "C:/Windows/System32/mspaint.exe"
        ]
    }
}

def open_app(app_name: str) -> Dict[str, Any]:
    """
    Opens a whitelisted application securely.
    """
    if not app_name:
        return {"success": False, "message": "Application name is required.", "data": {}}

    app_key = app_name.lower().strip()
    if app_key not in APP_WHITELIST:
        return {
            "success": False,
            "message": f"Security Check Failed: Application '{app_name}' is not in the whitelist.",
            "data": {}
        }

    config = APP_WHITELIST[app_key]
    user_profile = os.environ.get("USERPROFILE", "C:/Users/Default").replace("\\", "/")

    # Gather all candidate commands/paths to try
    candidates = []
    for cmd in config["commands"]:
        candidates.append(cmd)
    for path in config["fallbacks"]:
        formatted_path = path.format(USERPROFILE=user_profile)
        candidates.append(formatted_path)

    last_error = None
    for candidate in candidates:
        try:
            # On Windows, we use shell=False or shell=True depending on the executable.
            # However, explorer needs shell=False. Using Popen keeps it non-blocking.
            # Using creationflags to detached processes can prevent CMD window popup.
            # We will use subprocess.Popen
            
            # If path exists or it's a bare command, try executing
            if "/" in candidate or "\\" in candidate:
                if not os.path.exists(candidate):
                    continue # Try next candidate if fallback path does not exist
            
            # Start process without waiting for it to finish (non-blocking)
            proc = subprocess.Popen([candidate], shell=True if app_key == "explorer" else False)
            return {
                "success": True,
                "message": f"Successfully launched application '{app_name}' (PID: {proc.pid}).",
                "data": {"pid": proc.pid, "app": app_name}
            }
        except Exception as e:
            last_error = str(e)
            continue

    return {
        "success": False,
        "message": f"Failed to launch '{app_name}'. Error: {last_error or 'No valid paths found.'}",
        "data": {}
    }
