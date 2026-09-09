import json
from datetime import datetime
from typing import List, Dict, Any
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from notes.reminder_manager import get_due_reminders, mark_reminder_fired, update_reminder_execution

# Thread-safe in-memory notification queue for due reminders and completed scheduled tasks
_PENDING_NOTIFICATIONS: List[Dict[str, Any]] = []

def execute_scheduled_action(action_type: str, action_payload: Any, note: str) -> Dict[str, Any]:
    """
    Executes a scheduled companion tool action safely in the background.
    Supports email sending, app launching, or any registered companion tool.
    """
    try:
        from tool_registry import TOOL_HANDLERS
    except Exception as e:
        return {"success": False, "message": f"Tool registry import failed: {e}"}

    if not action_type or action_type == "reminder":
        return {"success": True, "message": "Spoken reminder triggered."}

    handler = TOOL_HANDLERS.get(action_type)
    if not handler:
        return {"success": False, "message": f"Action '{action_type}' is not a registered companion tool."}

    # Normalize payload
    payload = {}
    if isinstance(action_payload, dict):
        payload = dict(action_payload)
    elif isinstance(action_payload, str) and action_payload.strip():
        try:
            payload = json.loads(action_payload)
        except Exception:
            payload = {"input": action_payload}

    # Field alias normalizations
    if action_type == "send_email":
        if "to" in payload and "recipient" not in payload:
            payload["recipient"] = payload.pop("to")
        if "content" in payload and "body" not in payload:
            payload["body"] = payload.pop("content")
        if "text" in payload and "body" not in payload:
            payload["body"] = payload.pop("text")

    try:
        result = handler(**payload)
        return result
    except Exception as e:
        return {"success": False, "message": f"Action execution error: {str(e)}"}

def check_due_reminders_job():
    """
    Worker job executed periodically by BackgroundScheduler.
    Pulls due reminders, executes actions if scheduled, marks them fired,
    and pushes rich notifications to the queue for client consumption.
    """
    try:
        due_items = get_due_reminders()
        if not due_items:
            return

        for item in due_items:
            rem_id = item["id"]
            action_type = item.get("action_type") or "reminder"
            action_payload = item.get("action_payload")
            
            # 1. Advance recurrence or mark fired in DB
            mark_reminder_fired(rem_id)
            
            # 2. Autonomous Action Execution
            status = "completed"
            execution_res = None
            spoken_announcement = ""
            
            if action_type != "reminder":
                execution_res = execute_scheduled_action(action_type, action_payload, item["note"])
                success = bool(execution_res.get("success", False))
                status = "completed" if success else "failed"
                update_reminder_execution(rem_id, status=status, result=execution_res)
                
                if success:
                    if action_type == "send_email":
                        spoken_announcement = f"The scheduled email regarding '{item['note']}' has been sent successfully."
                    else:
                        spoken_announcement = f"The scheduled task to {item['note']} has been executed successfully."
                else:
                    error_msg = execution_res.get("message", "Execution failed")
                    spoken_announcement = f"I attempted to execute the scheduled task to {item['note']}, but encountered an issue: {error_msg}."
            else:
                update_reminder_execution(rem_id, status="completed", result={"type": "reminder_fired"})
                spoken_announcement = f"Excuse me, sir. This is your reminder: {item['note']}."
            
            notification = {
                "id": str(rem_id),
                "note": item["note"],
                "category": item.get("category", "general"),
                "trigger_at": item.get("trigger_at"),
                "recurrence": item.get("recurrence"),
                "action_type": action_type,
                "action_payload": action_payload,
                "status": status,
                "execution_result": execution_res,
                "spoken_announcement": spoken_announcement,
                "fired_at": datetime.now().isoformat()
            }
            _PENDING_NOTIFICATIONS.append(notification)
            print(f"[⏰ Task/Reminder Fired] ({action_type}) {item['note']} -> {spoken_announcement}")
    except Exception as e:
        print(f"[!] Error in check_due_reminders_job: {e}")

class ReminderScheduler:
    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self._is_running = False

    def start(self):
        """Starts the background reminder monitoring thread."""
        if not self._is_running:
            self.scheduler.add_job(
                check_due_reminders_job,
                trigger=IntervalTrigger(seconds=5),
                id="check_reminders",
                name="Check and fire due reminders",
                replace_existing=True
            )
            self.scheduler.start()
            self._is_running = True
            print("[✓] ReminderScheduler started (checking every 5s).")

    def shutdown(self):
        """Cleanly shuts down the scheduler thread pool."""
        if self._is_running:
            try:
                self.scheduler.shutdown(wait=False)
                self._is_running = False
                print("[✓] ReminderScheduler shut down.")
            except Exception as e:
                print(f"[!] Error stopping scheduler: {e}")

    def get_pending_notifications(self, clear: bool = True) -> List[Dict[str, Any]]:
        """Retrieves and optionally clears pending notifications."""
        global _PENDING_NOTIFICATIONS
        items = list(_PENDING_NOTIFICATIONS)
        if clear:
            _PENDING_NOTIFICATIONS.clear()
        return items

_scheduler_instance = None
def get_reminder_scheduler() -> ReminderScheduler:
    global _scheduler_instance
    if _scheduler_instance is None:
        _scheduler_instance = ReminderScheduler()
    return _scheduler_instance
