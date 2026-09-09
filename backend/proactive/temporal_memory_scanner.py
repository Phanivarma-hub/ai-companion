import os
import json
from datetime import datetime
from typing import Optional, Dict, Any
from pathlib import Path

from brain.brain_db import get_db
from notes.reminder_manager import list_reminders
from personality.personality_manager import get_active_personality
from memory.memory_classifier import call_gemini_api

def get_current_time_str() -> str:
    """Returns human-readable system time with weekday."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S (%A)")

def scan_memories_for_opportunity(history_titles: list = None) -> Optional[Dict[str, Any]]:
    """
    Performs an asynchronous LLM evaluation over the user's stored memories,
    preferences, and reminders to surface timely conversation topics unprompted.
    """
    if history_titles is None:
        history_titles = []

    db = get_db()
    conn = db.get_connection()
    cur = conn.cursor()

    cur.execute("SELECT key, value FROM memories WHERE category = 'preference'")
    preferences_data = {r["key"]: r["value"] for r in cur.fetchall()}

    cur.execute("SELECT category, key, value, importance FROM memories WHERE category != 'preference' ORDER BY importance DESC, updated_at DESC LIMIT 15")
    facts = [dict(r) for r in cur.fetchall()]

    summaries = [f"{f['category'].title()}: {f['key'].replace('_', ' ')} is {f['value']}" for f in facts[:5]]
    active_reminders = list_reminders(include_completed=False)

    # If there's literally no context recorded yet, no unprompted memory can be derived
    if not facts and not preferences_data and not active_reminders:
        print("[*] TemporalMemoryScanner: No memories or reminders available to evaluate.")
        return None

    active_p = get_active_personality()
    persona_name = active_p.get("name", "Alfred")
    persona_rules = active_p.get("rules", "")

    current_time = get_current_time_str()

    eval_prompt = f"""Current System Date & Time: {current_time}
Active Companion Persona: {persona_name}

Stored User Facts:
{json.dumps(facts[-15:], indent=2, ensure_ascii=False) if facts else "None"}

Stored User Preferences:
{json.dumps(preferences_data, indent=2, ensure_ascii=False) if preferences_data else "None"}

Recent Conversation Summaries:
{json.dumps(summaries[-5:], indent=2, ensure_ascii=False) if summaries else "None"}

Active Reminders / Commitments:
{json.dumps(active_reminders[-10:], indent=2, ensure_ascii=False) if active_reminders else "None"}

Recently Surfaced Topics (DO NOT REPEAT):
{json.dumps(history_titles[-10:], indent=2, ensure_ascii=False) if history_titles else "None"}

Analyze the memories, commitments, and current time. Determine if there is a genuine, high-value, caring reason to initiate a conversation right now (e.g. an interview today, a scheduled milestone, checking progress on a project they mentioned, or an unprompted thoughtful check-in).
Do not initiate if there is nothing timely or if it would feel forced or robotic.
"""

    system_instruction = f"""You are the proactive memory evaluator for {persona_name}.
Your job is to decide whether to unprompted check in on the user based on their stored memories and the current system time.
Adhere strictly to the persona of {persona_name} ({persona_rules}).

If an initiation is warranted:
- Set should_initiate to true.
- Provide a concise topic title (e.g., "Interview Follow-up", "Project Milestone").
- Provide a brief 1-sentence teaser for a visual glassmorphic nudge (e.g., "Hey! Didn't you have that design interview today?").
- Provide prompt_for_ai: instructions instructing {persona_name} how to speak warmly and naturally about this specific memory once the user acknowledges.

If no strong or timely reason exists, set should_initiate to false.
"""

    response_schema = {
        "type": "OBJECT",
        "properties": {
            "should_initiate": {"type": "BOOLEAN"},
            "reason": {"type": "STRING"},
            "topic": {"type": "STRING"},
            "preview_text": {"type": "STRING"},
            "prompt_for_ai": {"type": "STRING"}
        },
        "required": ["should_initiate"]
    }

    try:
        raw_response = call_gemini_api(
            prompt=eval_prompt,
            system_instruction=system_instruction,
            response_schema=response_schema
        )
        data = json.loads(raw_response)
        if data.get("should_initiate"):
            topic = data.get("topic", "Memory Check-in")
            preview = data.get("preview_text", f"{persona_name} has something on her mind...")
            prompt = data.get(
                "prompt_for_ai",
                f"You are {persona_name}. The user just acknowledged your nudge. Warmly initiate conversation regarding: {preview}"
            )
            print(f"[*] TemporalMemoryScanner: Found timely memory topic: '{topic}' - {preview}")
            return {
                "type": "memory",
                "title": topic,
                "preview_text": preview,
                "prompt_for_ai": prompt,
                "metadata": {
                    "reason": data.get("reason", ""),
                    "evaluated_at": current_time
                }
            }
        else:
            print("[*] TemporalMemoryScanner: Evaluated memories, no timely initiation needed at this time.")
            return None
    except Exception as e:
        print(f"[!] TemporalMemoryScanner: LLM evaluation error: {e}")
        return None
