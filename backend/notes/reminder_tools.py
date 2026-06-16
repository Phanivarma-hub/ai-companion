from notes.reminder_manager import add_reminder, list_reminders, delete_reminder as mgr_delete_reminder

def schedule_reminder(datetime: str, note: str) -> dict:
    """Saves a reminder at a specific datetime (ISO format: YYYY-MM-DDTHH:MM:SS)."""
    if not datetime or not note:
        return {
            "success": False,
            "message": "Datetime and note message are required.",
            "data": {}
        }
    return add_reminder(datetime, note)

def get_reminders() -> dict:
    """Lists all active (uncompleted) scheduled reminders."""
    try:
        active = list_reminders(include_completed=False)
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
    """Deletes a reminder by its ID."""
    if not id:
        return {
            "success": False,
            "message": "Reminder ID is required.",
            "data": {}
        }
    return mgr_delete_reminder(id)
