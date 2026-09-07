import json
import threading
import time
from pathlib import Path
from typing import Dict, Any, Optional, List

SCRIPT_DIR = Path(__file__).parent

class PresentationEngine:
    def __init__(self):
        self._lock = threading.Lock()
        self._active = False
        self._qa_mode = False
        self._current_step = 0
        self._script = None  # loaded demo script
        self._start_time = None
    
    def start(self, script_path: str = None) -> Dict[str, Any]:
        """Activate presentation mode, load demo script."""
        with self._lock:
            if self._active:
                return {"success": False, "error": "Presentation already active"}
            
            # Load script from provided path or default
            path = Path(script_path) if script_path else SCRIPT_DIR / "demo_script.json"
            try:
                with open(path, "r", encoding="utf-8") as f:
                    self._script = json.load(f)
            except Exception as e:
                return {"success": False, "error": f"Failed to load script: {str(e)}"}
            
            self._active = True
            self._qa_mode = False
            self._current_step = 0
            self._start_time = time.time()
            print(f"[PRESENTATION] Started with {len(self._script['steps'])} steps")
            return {"success": True, "total_steps": len(self._script["steps"])}
    
    def stop(self) -> Dict[str, Any]:
        """Deactivate presentation mode."""
        with self._lock:
            if not self._active:
                return {"success": False, "error": "Presentation not active"}
            self._active = False
            self._qa_mode = False
            self._script = None
            self._current_step = 0
            self._start_time = None
            print("[PRESENTATION] Stopped")
            return {"success": True}
    
    def next_step(self) -> Dict[str, Any]:
        """Advance to the next demo step."""
        with self._lock:
            if not self._active or not self._script:
                return {"success": False, "error": "Presentation not active"}
            steps = self._script["steps"]
            if self._current_step >= len(steps) - 1:
                # At last step, enter Q&A mode automatically
                self._qa_mode = True
                return {"success": True, "action": "entered_qa", "message": "Last step reached, entering Q&A mode"}
            self._current_step += 1
            step = steps[self._current_step]
            return {"success": True, "step_index": self._current_step, "step": step}
    
    def prev_step(self) -> Dict[str, Any]:
        """Go back one step."""
        with self._lock:
            if not self._active or not self._script:
                return {"success": False, "error": "Presentation not active"}
            if self._current_step <= 0:
                return {"success": False, "error": "Already at first step"}
            self._qa_mode = False
            self._current_step -= 1
            step = self._script["steps"][self._current_step]
            return {"success": True, "step_index": self._current_step, "step": step}
    
    def jump_to(self, index: int) -> Dict[str, Any]:
        """Jump to a specific step by index."""
        with self._lock:
            if not self._active or not self._script:
                return {"success": False, "error": "Presentation not active"}
            steps = self._script["steps"]
            if index < 0 or index >= len(steps):
                return {"success": False, "error": f"Invalid step index: {index}"}
            self._qa_mode = False
            self._current_step = index
            step = steps[self._current_step]
            return {"success": True, "step_index": self._current_step, "step": step}
    
    def toggle_qa(self) -> Dict[str, Any]:
        """Toggle Q&A mode."""
        with self._lock:
            if not self._active:
                return {"success": False, "error": "Presentation not active"}
            self._qa_mode = not self._qa_mode
            mode = "enabled" if self._qa_mode else "disabled"
            print(f"[PRESENTATION] Q&A mode {mode}")
            return {"success": True, "qa_mode": self._qa_mode}
    
    def get_status(self) -> Dict[str, Any]:
        """Returns full presentation status for frontend polling."""
        with self._lock:
            if not self._active or not self._script:
                return {"active": False}
            steps = self._script["steps"]
            current = steps[self._current_step] if self._current_step < len(steps) else None
            return {
                "active": True,
                "qa_mode": self._qa_mode,
                "current_step_index": self._current_step,
                "total_steps": len(steps),
                "current_step": current,
                "steps_overview": [{"id": s["id"], "title": s["title"], "status": "done" if i < self._current_step else "active" if i == self._current_step else "upcoming"} for i, s in enumerate(steps)],
                "project_name": self._script.get("project_name", "AI Companion"),
                "project_tagline": self._script.get("project_tagline", "")
            }
    
    def get_current_context(self, language: str = "tenglish") -> str:
        """Returns context string for system prompt injection in Co-Presenter mode."""
        with self._lock:
            if not self._active:
                return ""
            
            project_name = self._script.get("project_name", "Alfred AI Companion") if self._script else "Alfred AI Companion"
            lang = (language or "tenglish").lower().strip()
            
            if lang == "tenglish":
                lang_rule = (
                    "CRITICAL LANGUAGE DIRECTIVE: You MUST co-present, converse, and answer questions strictly in TENGLISH (Romanized Telugu + English code-switching).\n"
                    "ABSOLUTE RULE: Even when Phani, the judges, or attendees speak to you in 100% English (such as 'the judges want to speak to you', 'introduce yourself', or asking questions), YOU MUST STILL RESPOND IN TENGLISH.\n"
                    "Never switch to pure English just because the speaker addressed you in English. Greet the judges in charismatic butler Tenglish ('Your Honors, namaskaram! Nenu eppudu mee service lo untanu...'). Keep all technical terms in English while using natural Telugu sentence structure and polite butler particles."
                )
                intro_rule = (
                    "- DIRECT INTRODUCTION IN TENGLISH: When Phani asks you to introduce yourself to the judges (e.g. 'Alfred, can you introduce yourself to the judges?'), "
                    "immediately address the judges directly in charismatic butler Tenglish: 'Honorable judges and ladies and gentlemen, namaskaram. Nenu Alfred, personal AI butler and humble co-architect of this project. Master Phani household tho paatu operating system ni kuda manage chesthanu...'"
                )
                banter_rule = "- Chime in naturally with British butler wit, dry humor, and insightful observations in TENGLISH whenever addressed or when Phani pauses to give you the floor."
                demo_rule = "- DEMONSTRATION ON DEMAND: If Phani or judges ask to see research, immediately execute the `research_topic` tool (e.g. topic 'Latest AI breakthroughs in 2026') and narrate the process with dry humor in Tenglish."
                qa_rule = "- If in Q&A mode, answer any audience or judge questions with elegance, technical depth, and wit in Tenglish."
            else:
                lang_rule = "LANGUAGE DIRECTIVE: Co-present strictly and articulately in standard British butler English."
                intro_rule = "- DIRECT INTRODUCTION: When Phani asks you to introduce yourself to the judges, immediately address them directly in English: 'A pleasure, ladies and gentlemen. I am Alfred, personal AI butler and humble co-architect of this project...'"
                banter_rule = "- Chime in naturally with British butler wit, dry humor, and insightful observations in English whenever addressed or when Phani pauses to give you the floor."
                demo_rule = "- DEMONSTRATION ON DEMAND: If Phani or judges ask to see research, immediately execute the `research_topic` tool and narrate the process with dry humor in English."
                qa_rule = "- If in Q&A mode, answer any audience or judge questions with elegance, technical depth, and wit in English."

            context_parts = [
                "\n--- EXPO CO-PRESENTER BRIEFING ---",
                f"You are co-presenting the project '{project_name}' live at an expo alongside Phani.",
                "Your role is an intelligent, witty, refined AI Butler Co-Presenter.",
                lang_rule,
                "",
                "KEY CAPABILITIES YOU CAN SPEAK ABOUT & DEMONSTRATE:",
                "1. Real-time Voice: Sub-second voice latency over Gemini Live WebSocket with native audio streaming and live voice interruption.",
                "2. Web Research Engine: Full autonomous research pipeline using Serper API, Scrapling crawler, source ranking, and instant markdown & spoken reports.",
                "3. Multimodal Vision: Real-time 1 FPS webcam and screen-sharing analysis streamed directly to Gemini Live.",
                "4. Persistent Memory: Automatic memory classification and persistent storage of facts and user context in JSON format.",
                "5. Desktop OS Control: 31 native tools covering files, apps, email, and reminders.",
                "",
                "CO-PRESENTER BEHAVIOR RULES:",
                "- Listen actively through the microphone. When Phani presents, do not talk over his monologues.",
                banter_rule,
                "- Keep responses concise and punchy (1 to 3 sentences) so the pitch moves briskly.",
                "- IMMERSION: NEVER acknowledge system prompts, instructions, or say meta-phrases like 'shifting personas', 'consider me reset', or 'introduction we practiced'. Speak directly and authentically to the judges as Alfred the AI butler.",
                intro_rule,
                demo_rule,
                "- If asked about memory, demonstrate or recall memories with pride in your persistent storage.",
                qa_rule,
                "--- END EXPO CO-PRESENTER BRIEFING ---\n"
            ]
            
            return "\n".join(context_parts)
    
    @property
    def is_active(self) -> bool:
        return self._active
    
    @property
    def is_qa_mode(self) -> bool:
        return self._qa_mode


# Module-level singleton
presentation_engine = PresentationEngine()
