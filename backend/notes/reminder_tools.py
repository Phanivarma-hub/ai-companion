from typing import Optional, Any
from notes.reminder_manager import (
    add_reminder,
    list_reminders,
    delete_reminder as mgr_delete_reminder,
    snooze_reminder as mgr_snooze_reminder,
    complete_reminder as mgr_complete_reminder
)

def schedule_reminder(
    datetime: str,
    note: str,
    category: str = "general",
    recurrence: Optional[str] = None,
    action_type: str = "reminder",
    action_payload: Optional[Any] = None
) -> dict:
    """
    Saves a reminder or scheduled task at a specific datetime (ISO format: YYYY-MM-DDTHH:MM:SS).
    Supports:
      - Plain spoken reminders: action_type="reminder" (e.g. oven, medicine).
      - Scheduled autonomous tasks: action_type="send_email", "open_app", etc., with tool parameters passed in action_payload.
      - Optional recurrence: 'daily', 'weekly', 'monthly'.
      - Category: 'work', 'health', 'personal', 'urgent', 'general'.
    """
    if not datetime or not note:
        return {
            "success": False,
            "message": "Datetime and note message are required.",
            "data": {}
        }
    return add_reminder(
        datetime_str=datetime,
        note=note,
        category=category,
        recurrence=recurrence,
        action_type=action_type,
        action_payload=action_payload
    )

def get_reminders(category: Optional[str] = None) -> dict:
    """Lists all active (uncompleted) scheduled reminders, optionally filtered by category."""
    try:
        active = list_reminders(include_completed=False, category=category)
        return {
            "success": True,
            "message": f"Found {len(active)} active reminder(s).",
            "data": {
                "reminders": active
            }
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Failed to list reminders: {str(e)}",
            "data": {}
        }

def remove_reminder(id: str) -> dict:
    """Deletes or cancels a scheduled reminder by its unique ID."""
    if not id:
        return {
            "success": False,
            "message": "Reminder ID is required.",
            "data": {}
        }
    return mgr_delete_reminder(id)

def snooze_reminder(id: str, minutes: int = 15) -> dict:
    """Snoozes an active reminder for a given number of minutes (defaults to 15m)."""
    if not id:
        return {"success": False, "message": "Reminder ID is required."}
    return mgr_snooze_reminder(id, minutes=minutes)

def complete_reminder(id: str) -> dict:
    """Marks a reminder as completed."""
    if not id:
        return {"success": False, "message": "Reminder ID is required."}
    return mgr_complete_reminder(id)
