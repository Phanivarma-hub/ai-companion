import os
import json
import uuid
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent
REMINDERS_FILE = BASE_DIR / "data" / "reminders.json"

def ensure_reminders_file():
    os.makedirs(REMINDERS_FILE.parent, exist_ok=True)
    if not REMINDERS_FILE.exists():
        with open(REMINDERS_FILE, "w", encoding="utf-8") as f:
            json.dump([], f, indent=4)

def load_reminders() -> list:
    ensure_reminders_file()
    try:
        with open(REMINDERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"[!] Error loading reminders: {e}")
        return []

def save_reminders(reminders: list) -> bool:
    ensure_reminders_file()
    try:
        with open(REMINDERS_FILE, "w", encoding="utf-8") as f:
            json.dump(reminders, f, indent=4)
        return True
    except Exception as e:
        print(f"[!] Error saving reminders: {e}")
        return False

def add_reminder(datetime_str: str, note: str) -> dict:
    """
    Adds a reminder.
    datetime_str should be an ISO-like string: YYYY-MM-DDTHH:MM:SS or YYYY-MM-DD HH:MM:SS
    """
    if not datetime_str or not note:
        return {
            "success": False,
            "message": "Datetime and note message are required."
        }
    
    # Try parsing to validate format
    try:
        # Normalize format (replace space with T)
        normalized_dt = datetime_str.replace(" ", "T")
        # Support both with and without seconds
        if len(normalized_dt) == 16: # YYYY-MM-DDTHH:MM
            parsed_dt = datetime.strptime(normalized_dt, "%Y-%m-%dT%H:%M")
            normalized_dt = parsed_dt.strftime("%Y-%m-%dT%H:%M:%S")
        else:
            parsed_dt = datetime.fromisoformat(normalized_dt)
            normalized_dt = parsed_dt.strftime("%Y-%m-%dT%H:%M:%S")
    except Exception as e:
        return {
            "success": False,
            "message": f"Invalid datetime format '{datetime_str}'. Use ISO format YYYY-MM-DDTHH:MM:SS. Error: {str(e)}"
        }

    reminders = load_reminders()
    reminder_id = str(uuid.uuid4())[:8] # Simple short ID
    
    new_reminder = {
        "id": reminder_id,
        "datetime": normalized_dt,
        "note": note,
        "completed": False,
        "created_at": datetime.now().isoformat()
    }
    
    reminders.append(new_reminder)
    if save_reminders(reminders):
        return {
            "success": True,
            "message": f"Reminder scheduled for {normalized_dt}.",
            "data": new_reminder
        }
    else:
        return {
            "success": False,
            "message": "Failed to save the reminder."
        }

def list_reminders(include_completed: bool = False) -> list:
    reminders = load_reminders()
    if not include_completed:
        reminders = [r for r in reminders if not r.get("completed", False)]
    # Sort reminders by scheduled date ascending
    reminders.sort(key=lambda x: x["datetime"])
    return reminders

def delete_reminder(reminder_id: str) -> dict:
    reminders = load_reminders()
    initial_len = len(reminders)
    reminders = [r for r in reminders if r["id"] != reminder_id]
    
    if len(reminders) == initial_len:
        return {
            "success": False,
            "message": f"Reminder with ID '{reminder_id}' not found."
        }
        
    if save_reminders(reminders):
        return {
            "success": True,
            "message": f"Reminder '{reminder_id}' deleted successfully."
        }
    else:
        return {
            "success": False,
            "message": "Failed to update reminders list after deletion."
        }

def complete_reminder(reminder_id: str) -> dict:
    reminders = load_reminders()
    found = False
    for r in reminders:
        if r["id"] == reminder_id:
            r["completed"] = True
            found = True
            break
            
    if not found:
        return {
            "success": False,
            "message": f"Reminder with ID '{reminder_id}' not found."
        }
        
    if save_reminders(reminders):
        return {
            "success": True,
            "message": f"Reminder '{reminder_id}' marked as completed."
        }
    else:
        return {
            "success": False,
            "message": "Failed to complete reminder."
        }
