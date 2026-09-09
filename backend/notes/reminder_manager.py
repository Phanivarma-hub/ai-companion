import datetime
import json
from typing import Dict, Any, List, Optional
from brain.brain_db import get_db

def normalize_iso_datetime(datetime_str: str) -> str:
    """Normalizes various datetime strings to ISO format YYYY-MM-DDTHH:MM:SS."""
    s = datetime_str.replace(" ", "T").strip()
    if len(s) == 16:  # YYYY-MM-DDTHH:MM
        s += ":00"
    dt = datetime.datetime.fromisoformat(s)
    return dt.strftime("%Y-%m-%dT%H:%M:%S")

def add_reminder(
    datetime_str: str,
    note: str,
    category: str = "general",
    recurrence: Optional[str] = None,
    location: Optional[str] = None,
    action_type: str = "reminder",
    action_payload: Optional[Any] = None
) -> Dict[str, Any]:
    """
    Schedules a new reminder or deferred action task in BrainDB.
    Supports recurrence ('daily', 'weekly', 'monthly'), categorization,
    and scheduled actions ('send_email', 'open_app', etc.).
    """
    if not datetime_str or not note:
        return {"success": False, "message": "Datetime and note message are required."}

    try:
        iso_trigger = normalize_iso_datetime(datetime_str)
    except Exception as e:
        return {"success": False, "message": f"Invalid datetime '{datetime_str}'. Use ISO format YYYY-MM-DDTHH:MM:SS. Error: {e}"}

    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()
    now = datetime.datetime.now().isoformat()
    clean_cat = category.strip().lower() if category else "general"
    clean_recur = recurrence.strip().lower() if recurrence else None
    clean_action_type = action_type.strip().lower() if action_type else "reminder"

    payload_str = None
    if action_payload is not None:
        if isinstance(action_payload, (dict, list)):
            payload_str = json.dumps(action_payload)
        else:
            payload_str = str(action_payload)

    cur.execute("""
        INSERT INTO reminders (note, category, trigger_at, recurrence, location, completed, fired, fire_count, action_type, action_payload, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, 0, 0, 0, ?, ?, 'pending', ?, ?)
    """, (note.strip(), clean_cat, iso_trigger, clean_recur, location, clean_action_type, payload_str, now, now))
    conn.commit()
    rem_id = cur.lastrowid

    return {
        "success": True,
        "message": f"Reminder scheduled for {iso_trigger} ({clean_cat}).",
        "data": {
            "id": str(rem_id),
            "datetime": iso_trigger,
            "note": note.strip(),
            "category": clean_cat,
            "recurrence": clean_recur,
            "action_type": clean_action_type,
            "action_payload": action_payload,
            "completed": False
        }
    }

def list_reminders(include_completed: bool = False, category: Optional[str] = None) -> List[Dict[str, Any]]:
    """Lists scheduled reminders with sorting by trigger time."""
    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()

    query = "SELECT * FROM reminders WHERE 1=1"
    params = []

    if not include_completed:
        query += " AND completed = 0"
    if category:
        query += " AND category = ?"
        params.append(category.strip().lower())

    query += " ORDER BY trigger_at ASC"
    cur.execute(query, params)

    reminders = []
    for r in cur.fetchall():
        payload = None
        if r["action_payload"]:
            try:
                payload = json.loads(r["action_payload"])
            except Exception:
                payload = r["action_payload"]

        reminders.append({
            "id": str(r["id"]),
            "datetime": r["trigger_at"],
            "note": r["note"],
            "category": r["category"],
            "recurrence": r["recurrence"],
            "location": r["location"],
            "action_type": r["action_type"] or "reminder",
            "action_payload": payload,
            "status": r["status"] or "pending",
            "execution_result": r["execution_result"],
            "completed": bool(r["completed"]),
            "fired": bool(r["fired"]),
            "created_at": r["created_at"]
        })
    return reminders

def update_reminder_execution(reminder_id: Any, status: str, result: Any = None) -> Dict[str, Any]:
    """Updates the execution status and serialized result for a reminder."""
    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()
    now = datetime.datetime.now().isoformat()

    res_str = None
    if result is not None:
        if isinstance(result, (dict, list)):
            res_str = json.dumps(result)
        else:
            res_str = str(result)

    cur.execute("""
        UPDATE reminders
        SET status = ?, execution_result = ?, updated_at = ?
        WHERE id = ?
    """, (status, res_str, now, int(reminder_id)))
    conn.commit()
    return {"success": True, "reminder_id": reminder_id, "status": status}

def delete_reminder(reminder_id: Any) -> Dict[str, Any]:
    """Deletes a reminder by ID."""
    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()

    cur.execute("DELETE FROM reminders WHERE id = ?", (int(reminder_id),))
    conn.commit()

    if cur.rowcount == 0:
        return {"success": False, "message": f"Reminder ID '{reminder_id}' not found."}
    return {"success": True, "message": f"Reminder '{reminder_id}' deleted successfully."}

def complete_reminder(reminder_id: Any) -> Dict[str, Any]:
    """Marks a reminder as completed."""
    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()
    now = datetime.datetime.now().isoformat()

    cur.execute("UPDATE reminders SET completed = 1, updated_at = ? WHERE id = ?", (now, int(reminder_id)))
    conn.commit()

    if cur.rowcount == 0:
        return {"success": False, "message": f"Reminder ID '{reminder_id}' not found."}
    return {"success": True, "message": f"Reminder '{reminder_id}' marked as completed."}

def snooze_reminder(reminder_id: Any, minutes: int = 15) -> Dict[str, Any]:
    """Snoozes an active reminder by N minutes."""
    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()

    cur.execute("SELECT * FROM reminders WHERE id = ?", (int(reminder_id),))
    row = cur.fetchone()
    if not row:
        return {"success": False, "message": f"Reminder '{reminder_id}' not found."}

    new_trigger = (datetime.datetime.now() + datetime.timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%S")
    now = datetime.datetime.now().isoformat()

    cur.execute("""
        UPDATE reminders
        SET trigger_at = ?, snoozed_until = ?, fired = 0, updated_at = ?
        WHERE id = ?
    """, (new_trigger, new_trigger, now, int(reminder_id)))
    conn.commit()

    return {"success": True, "message": f"Reminder snoozed for {minutes} minutes (until {new_trigger})."}

def get_due_reminders() -> List[Dict[str, Any]]:
    """Returns all untriggered reminders whose trigger time has passed."""
    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()
    now_str = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

    cur.execute("""
        SELECT * FROM reminders
        WHERE completed = 0 AND fired = 0 AND trigger_at <= ?
        ORDER BY trigger_at ASC
    """, (now_str,))

    return [dict(r) for r in cur.fetchall()]

def mark_reminder_fired(reminder_id: int) -> Dict[str, Any]:
    """
    Marks a reminder as fired. If it is recurring, advances trigger_at to the next interval.
    """
    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()

    cur.execute("SELECT * FROM reminders WHERE id = ?", (reminder_id,))
    row = cur.fetchone()
    if not row:
        return {"success": False}

    recurrence = row["recurrence"]
    now = datetime.datetime.now()
    now_iso = now.isoformat()
    new_fire_count = (row["fire_count"] or 0) + 1

    if recurrence == "daily":
        next_dt = now + datetime.timedelta(days=1)
        next_trigger = next_dt.strftime("%Y-%m-%dT%H:%M:%S")
        cur.execute("""
            UPDATE reminders
            SET trigger_at = ?, fire_count = ?, fired = 0, updated_at = ?
            WHERE id = ?
        """, (next_trigger, new_fire_count, now_iso, reminder_id))
    elif recurrence == "weekly":
        next_dt = now + datetime.timedelta(days=7)
        next_trigger = next_dt.strftime("%Y-%m-%dT%H:%M:%S")
        cur.execute("""
            UPDATE reminders
            SET trigger_at = ?, fire_count = ?, fired = 0, updated_at = ?
            WHERE id = ?
        """, (next_trigger, new_fire_count, now_iso, reminder_id))
    elif recurrence == "monthly":
        next_dt = now + datetime.timedelta(days=30)
        next_trigger = next_dt.strftime("%Y-%m-%dT%H:%M:%S")
        cur.execute("""
            UPDATE reminders
            SET trigger_at = ?, fire_count = ?, fired = 0, updated_at = ?
            WHERE id = ?
        """, (next_trigger, new_fire_count, now_iso, reminder_id))
    else:
        # One-shot reminder
        cur.execute("""
            UPDATE reminders
            SET fired = 1, fire_count = ?, updated_at = ?
            WHERE id = ?
        """, (new_fire_count, now_iso, reminder_id))

    conn.commit()
    return {"success": True, "reminder_id": reminder_id}

# Backwards compatibility alias
load_reminders = list_reminders
