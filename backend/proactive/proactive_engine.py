import time
import uuid
import threading
from datetime import datetime
from typing import Optional, Dict, Any, List

from config import config_manager
from personality.personality_manager import get_active_personality
from proactive.proactive_schemas import (
    ProactiveCandidate,
    ProactiveStatusResponse,
    ProactiveCheckResponse
)
from proactive.temporal_memory_scanner import scan_memories_for_opportunity

class ProactiveEngine:
    """
    Core engine managing Meiko's autonomous proactive behavior.
    Tracks user inactivity, evaluates temporal memories, and serves
    unprompted conversation initiation candidates with strict anti-annoyance guardrails.
    """
    def __init__(self):
        self.lock = threading.Lock()
        self.last_activity_time = time.time()
        self.last_checkin_time: Optional[float] = None
        self.pending_candidate: Optional[Dict[str, Any]] = None
        self.history_topics: List[str] = []
        self.is_evaluating = False
        self._stop_worker = False
        self._worker_thread: Optional[threading.Thread] = None

    def start(self):
        """Starts the background proactive evaluation loop."""
        if self._worker_thread and self._worker_thread.is_alive():
            return
        self._stop_worker = False
        self._worker_thread = threading.Thread(target=self._background_loop, daemon=True, name="ProactiveEngineWorker")
        self._worker_thread.start()
        print("[*] ProactiveEngine background worker started.")

    def stop(self):
        """Stops the background proactive worker."""
        self._stop_worker = True
        if self._worker_thread and self._worker_thread.is_alive():
            self._worker_thread.join(timeout=2.0)
            print("[*] ProactiveEngine background worker stopped.")

    def touch(self, activity_type: str = "user_input"):
        """Records user activity to reset the inactivity timer."""
        with self.lock:
            self.last_activity_time = time.time()
            # If the user spontaneously spoke or interacted, clear pending unacknowledged nudge
            if activity_type == "user_input" and self.pending_candidate:
                print(f"[*] ProactiveEngine: User engaged spontaneously ({activity_type}), clearing pending nudge.")
                self.pending_candidate = None

    def get_idle_seconds(self) -> float:
        return max(0.0, time.time() - self.last_activity_time)

    def get_idle_threshold_seconds(self) -> float:
        idle_mins = config_manager.get("proactive_idle_minutes")
        if idle_mins is None or idle_mins <= 0:
            idle_mins = 45
        return float(idle_mins * 60)

    def get_cooldown_seconds(self) -> float:
        cd_mins = config_manager.get("proactive_cooldown_minutes")
        if cd_mins is None or cd_mins <= 0:
            cd_mins = 60
        return float(cd_mins * 60)

    def get_cooldown_remaining(self) -> float:
        if not self.last_checkin_time:
            return 0.0
        elapsed = time.time() - self.last_checkin_time
        return max(0.0, self.get_cooldown_seconds() - elapsed)

    def is_enabled(self) -> bool:
        val = config_manager.get("proactive_enabled")
        return True if val is None else bool(val)

    def get_status(self) -> ProactiveStatusResponse:
        """Returns comprehensive real-time status of the proactive engine."""
        with self.lock:
            enabled = self.is_enabled()
            idle_sec = self.get_idle_seconds()
            threshold_sec = self.get_idle_threshold_seconds()
            cooldown_rem = self.get_cooldown_remaining()
            has_pending = self.pending_candidate is not None
            candidate_type = self.pending_candidate.get("type") if has_pending else None

            last_act_str = datetime.fromtimestamp(self.last_activity_time).strftime("%Y-%m-%d %H:%M:%S")
            last_chk_str = datetime.fromtimestamp(self.last_checkin_time).strftime("%Y-%m-%d %H:%M:%S") if self.last_checkin_time else None

            return ProactiveStatusResponse(
                enabled=enabled,
                idle_seconds=round(idle_sec, 1),
                idle_threshold_seconds=threshold_sec,
                last_activity_time=last_act_str,
                last_checkin_time=last_chk_str,
                cooldown_remaining_seconds=round(cooldown_rem, 1),
                is_candidate_ready=has_pending,
                candidate_type=candidate_type
            )

    def check_for_candidate(self, force: bool = False) -> Optional[ProactiveCandidate]:
        """
        Evaluates whether a proactive candidate should be surfaced.
        Returns the pending candidate if ready.
        """
        with self.lock:
            if self.pending_candidate:
                return ProactiveCandidate(**self.pending_candidate)

            if not self.is_enabled():
                return None

            idle_sec = self.get_idle_seconds()
            threshold_sec = self.get_idle_threshold_seconds()
            cooldown_rem = self.get_cooldown_remaining()

            if not force:
                if idle_sec < threshold_sec:
                    return None
                if cooldown_rem > 0:
                    return None

        # Outside the lock, evaluate opportunity
        return self._evaluate_and_stage_candidate(force=force)

    def _evaluate_and_stage_candidate(self, force: bool = False) -> Optional[ProactiveCandidate]:
        if self.is_evaluating:
            return None

        self.is_evaluating = True
        try:
            active_p = get_active_personality()
            persona_name = active_p.get("name", "Alfred")

            # 1. Attempt LLM-based memory grounding first
            candidate_dict = None
            try:
                candidate_dict = scan_memories_for_opportunity(history_titles=self.history_topics)
            except Exception as e:
                print(f"[!] ProactiveEngine: Error scanning memories: {e}")

            # 2. Fallback to general inactivity check-in if no specific memory matched
            if not candidate_dict:
                cid = str(uuid.uuid4())
                preview = f"{persona_name} noticed you've been working quietly and wants to check in."
                if persona_name.lower() == "alfred":
                    preview = "Alfred wishes to inquire if you require any tea or assistance with your current task."
                    prompt = "In character as Alfred, formally and courteously check in on the user after a quiet hour. Inquire if they need any assistance, a brief break, or refreshments."
                else:
                    preview = f"{persona_name} noticed you've been quiet for a while and wants to say hi!"
                    prompt = f"In character as {persona_name}, warmly and gently check in on the user after an extended quiet period. Ask how their work or evening is going and invite a relaxing chat or quick break."

                candidate_dict = {
                    "id": cid,
                    "type": "inactivity",
                    "title": "Quiet Check-in",
                    "preview_text": preview,
                    "prompt_for_ai": prompt,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "metadata": {
                        "idle_minutes": round(self.get_idle_seconds() / 60, 1),
                        "personality": persona_name
                    }
                }
            else:
                candidate_dict["id"] = str(uuid.uuid4())
                candidate_dict["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            with self.lock:
                self.pending_candidate = candidate_dict
                self.last_checkin_time = time.time()
                self.history_topics.append(candidate_dict.get("title", "Check-in"))
                if len(self.history_topics) > 30:
                    self.history_topics.pop(0)

                print(f"[*] ProactiveEngine: Staged new candidate: [{candidate_dict['type']}] '{candidate_dict['title']}'")
                return ProactiveCandidate(**candidate_dict)

        finally:
            self.is_evaluating = False

    def handle_feedback(self, candidate_id: str, action: str) -> Dict[str, Any]:
        """
        Handles user interaction with a proactive candidate:
        - "accepted": User acknowledged the visual nudge / chime to hear Meiko speak
        - "dismissed": User dismissed the nudge
        - "snoozed": Postpone reminder/check-in for 15 minutes
        """
        with self.lock:
            current_id = self.pending_candidate.get("id") if self.pending_candidate else None
            if not current_id or current_id != candidate_id:
                # Even if ID differs, process dismiss/snooze cleanly
                pass

            candidate_copy = dict(self.pending_candidate) if self.pending_candidate else None

            if action == "accepted":
                print(f"[*] ProactiveEngine: Candidate '{candidate_id}' ACCEPTED by user.")
                # Clear pending candidate now that user is engaging with it
                self.pending_candidate = None
                self.last_activity_time = time.time()
                return {"success": True, "action": "accepted", "candidate": candidate_copy}

            elif action == "dismissed":
                print(f"[*] ProactiveEngine: Candidate '{candidate_id}' DISMISSED by user.")
                self.pending_candidate = None
                self.last_checkin_time = time.time()  # Start cooldown timer
                return {"success": True, "action": "dismissed"}

            elif action == "snoozed":
                print(f"[*] ProactiveEngine: Candidate '{candidate_id}' SNOOZED for 15 minutes.")
                self.pending_candidate = None
                # Set last activity time such that idle threshold will hit in 15 minutes
                threshold = self.get_idle_threshold_seconds()
                self.last_activity_time = time.time() - max(0.0, threshold - (15 * 60))
                # Clear cooldown timer to allow snoozed prompt to trigger
                self.last_checkin_time = None
                return {"success": True, "action": "snoozed", "snooze_minutes": 15}

            else:
                return {"success": False, "error": f"Unknown action: {action}"}

    def _background_loop(self):
        """Worker thread running in the background."""
        while not self._stop_worker:
            try:
                if self.is_enabled():
                    idle_sec = self.get_idle_seconds()
                    threshold_sec = self.get_idle_threshold_seconds()
                    cooldown_rem = self.get_cooldown_remaining()

                    # Trigger evaluation if threshold exceeded, no cooldown, and no pending candidate
                    if idle_sec >= threshold_sec and cooldown_rem <= 0 and not self.pending_candidate:
                        print(f"[*] ProactiveEngine: Idle threshold reached ({round(idle_sec/60, 1)}m >= {round(threshold_sec/60, 1)}m). Evaluating proactive opportunity...")
                        self._evaluate_and_stage_candidate(force=False)
            except Exception as e:
                print(f"[!] ProactiveEngine worker loop error: {e}")

            # Sleep in small increments to allow responsive shutdown
            for _ in range(30):
                if self._stop_worker:
                    break
                time.sleep(1.0)

# Global singleton instance
proactive_engine = ProactiveEngine()
