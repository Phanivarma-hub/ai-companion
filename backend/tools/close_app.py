import psutil
from typing import Dict, Any

# Whitelisted processes that can be closed
ALLOWED_PROCESS_NAMES = {
    # Browsers
    "chrome": ["chrome.exe", "chrome"],
    "edge": ["msedge.exe", "msedge"],
    "firefox": ["firefox.exe", "firefox"],

    # Code Editors
    "vscode": ["code.exe", "code"],
    "code": ["code.exe", "code"],
    "cursor": ["cursor.exe", "cursor"],
    "pycharm": ["pycharm64.exe", "pycharm.exe", "pycharm"],

    # Terminals
    "cmd": ["cmd.exe", "cmd"],
    "powershell": ["powershell.exe", "powershell"],
    "windows_terminal": ["wt.exe", "wt"],

    # File Management
    "explorer": ["explorer.exe", "explorer"],
    "notepad": ["notepad.exe", "notepad"],
    "notepad++": ["notepad++.exe", "notepad++"],

    # Media & Communication
    "discord": ["discord.exe", "discord"],
    "spotify": ["spotify.exe", "spotify"],
    "vlc": ["vlc.exe", "vlc"],

    # Productivity
    "obsidian": ["obsidian.exe", "obsidian"],
    "steam": ["steam.exe", "steam"],
    "task_manager": ["taskmgr.exe", "taskmgr"],
    "calculator": ["calc.exe", "calc"],
    "paint": ["mspaint.exe", "mspaint"]
}

def close_app(app_name: str) -> Dict[str, Any]:
    """
    Terminates running instances of a whitelisted application safely using psutil.
    """
    if not app_name:
        return {"success": False, "message": "Application name is required.", "data": {}}

    app_key = app_name.lower().strip()
    if app_key not in ALLOWED_PROCESS_NAMES:
        return {
            "success": False,
            "message": f"Security Check Failed: Application '{app_name}' is not allowed to be closed or is system-critical.",
            "data": {}
        }

    target_names = ALLOWED_PROCESS_NAMES[app_key]
    terminated_count = 0
    errors = []

    # Iterate through all running processes
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            proc_name = proc.info['name']
            if proc_name and any(t_name.lower() in proc_name.lower() for t_name in target_names):
                # Graceful termination
                proc.terminate()
                terminated_count += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess) as e:
            errors.append(f"PID {proc.pid if proc else 'unknown'}: {str(e)}")
            continue

    if terminated_count > 0:
        return {
            "success": True,
            "message": f"Successfully terminated {terminated_count} instance(s) of '{app_name}'.",
            "data": {"count": terminated_count}
        }
    else:
        err_msg = f"No running processes found for '{app_name}'."
        if errors:
            err_msg += f" Process access errors: {', '.join(errors[:3])}"
        return {
            "success": False,
            "message": err_msg,
            "data": {}
        }
