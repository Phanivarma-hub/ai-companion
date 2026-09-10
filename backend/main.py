import os
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, HTMLResponse
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
import urllib.request
import json

from security import SAFE_ROOT
from tool_dispatcher import dispatch_tool
from tool_registry import GEMINI_TOOL_SCHEMAS, TOOL_RISK_CLASSIFICATION, TOOL_METADATA

from gmail.auth import get_login_url, handle_callback_code, get_connected_email
from gmail.token_manager import load_token, delete_token

from calendar_service.calendar_tools import (
    get_calendar_calendars,
    get_calendar_events,
    create_calendar_event,
    update_calendar_event,
    delete_calendar_event,
    find_free_time
)

from memory.memory_manager import get_memory_context, process_incoming_message_for_memory
from config import config_manager
import personality.personality_manager as pm
from notes.note_manager import list_all_notes, read_note_content, save_markdown_note, update_markdown_note, delete_markdown_note
from notes.reminder_manager import list_reminders, add_reminder, delete_reminder, complete_reminder
from proactive.proactive_engine import proactive_engine
from proactive.proactive_schemas import (
    ProactiveStatusResponse,
    ProactiveTouchRequest,
    ProactiveCheckResponse,
    ProactiveFeedbackRequest,
    ProactiveSettingsUpdateRequest
)
from presentation.presentation_engine import presentation_engine

# Ensure the workspace and logs directory are created on startup
os.makedirs(SAFE_ROOT, exist_ok=True)
print(f"[*] Secure Workspace initialized at: {SAFE_ROOT}")

# 2. FastAPI Application Initialize
app = FastAPI(
    title="Gemini AI Companion Secure Desktop Tool Backend",
    version="1.0.0",
    description="Local secure FastAPI server for sandboxed OS actions."
)

@app.on_event("startup")
async def startup_event():
    proactive_engine.start()
    try:
        from path_utils import migrate_repository_data
        migrate_repository_data()
        
        from brain.brain_db import get_db
        from brain.migrator import migrate_legacy_data_if_needed
        from brain.reminder_scheduler import get_reminder_scheduler
        get_db()
        migrate_legacy_data_if_needed()
        get_reminder_scheduler().start()
        print("[✓] Super Brain subsystems online.")
    except Exception as e:
        print(f"[!] Warning during Super Brain startup: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    proactive_engine.stop()
    try:
        from brain.reminder_scheduler import get_reminder_scheduler
        get_reminder_scheduler().shutdown()
    except Exception as e:
        print(f"[!] Error during scheduler shutdown: {e}")
    try:
        from browser.browser_manager import get_browser_manager
        get_browser_manager().shutdown()
    except Exception as e:
        print(f"[!] Error during browser shutdown: {e}")


# 3. CORS Configuration
# Restricting to local development ports and Electron file:// context
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex="file://.*|chrome-extension://.*|http://localhost:.*|http://127.0.0.1:.*",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Helpers for settings masking and connectivity testing
def mask_key(key: str) -> str:
    if not key:
        return ""
    if len(key) <= 10:
        return "***********"
    return f"{key[:6]}************{key[-3:]}"

def test_gemini_key(api_key: str) -> bool:
    api_key = api_key.strip().strip('"').strip("'")
    if not api_key:
        return False
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    contents = {
        "contents": [
            {"parts": [{"text": "Hello"}]}
        ]
    }
    headers = {"Content-Type": "application/json"}
    req = urllib.request.Request(
        url,
        data=json.dumps(contents).encode("utf-8"),
        headers=headers,
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            res = json.loads(response.read().decode("utf-8"))
            if "candidates" in res:
                return True
    except Exception as e:
        print(f"[!] Test Gemini API key failed: {e}")
    return False

def test_serper_key(api_key: str) -> bool:
    api_key = api_key.strip().strip('"').strip("'")
    if not api_key:
        return False
    url = "https://google.serper.dev/search"
    headers = {
        "X-API-KEY": api_key,
        "Content-Type": "application/json"
    }
    payload = {
        "q": "test",
        "num": 1
    }
    try:
        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data_bytes, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=8) as response:
            res = json.loads(response.read().decode("utf-8"))
            if "searchParameters" in res or "organic" in res:
                return True
    except Exception as e:
        print(f"[!] Test Serper API key failed: {e}")
    return False

# 4. Pydantic Schemas for Requests
class ToolRequest(BaseModel):
    tool: str
    args: Dict[str, Any] = {}

class MessageProcessRequest(BaseModel):
    message: str

class SettingsUpdateRequest(BaseModel):
    gemini_api_key: Optional[str] = None
    serper_api_key: Optional[str] = None
    google_client_id: Optional[str] = None
    google_client_secret: Optional[str] = None
    voice_enabled: Optional[bool] = None
    developer_mode: Optional[bool] = None
    research_enabled: Optional[bool] = None
    theme: Optional[str] = None
    active_personality: Optional[str] = None
    language: Optional[str] = None
    proactive_enabled: Optional[bool] = None
    proactive_idle_minutes: Optional[int] = None
    proactive_cooldown_minutes: Optional[int] = None

class SetLanguageRequest(BaseModel):
    language: str

class TestKeyRequest(BaseModel):
    provider: str
    api_key: str

class SetActivePersonalityRequest(BaseModel):
    id: str

class PersonalityCreateUpdateRequest(BaseModel):
    id: str
    name: str
    description: str
    author: Optional[str] = "User"
    version: Optional[str] = "1.0"
    voice: str
    system_prompt: str
    rules: str
    tags: Optional[list] = []

class NoteCreateRequest(BaseModel):
    title: str
    content: str

class NoteUpdateRequest(BaseModel):
    filename: str
    title: str
    content: str

class NoteDeleteRequest(BaseModel):
    filename: str

class ReminderCreateRequest(BaseModel):
    datetime: str
    note: str
    category: Optional[str] = "general"
    recurrence: Optional[str] = None
    action_type: Optional[str] = "reminder"
    action_payload: Optional[Any] = None

class ReminderDeleteRequest(BaseModel):
    id: str

class CalendarEventCreateRequest(BaseModel):
    summary: str
    start_time: str
    end_time: str
    description: Optional[str] = ""
    location: Optional[str] = ""
    attendees: Optional[List[str]] = None
    calendar_id: Optional[str] = "primary"
    sync_to_reminders: Optional[bool] = True

class CalendarEventUpdateRequest(BaseModel):
    event_id: str
    summary: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    attendees: Optional[List[str]] = None
    calendar_id: Optional[str] = "primary"

class CalendarFreeTimeRequest(BaseModel):
    time_min: Optional[str] = None
    time_max: Optional[str] = None
    duration_minutes: Optional[int] = 30
    calendar_ids: Optional[List[str]] = None

# 5. REST Endpoints
@app.get("/health")
async def health_check():
    """
    Health check endpoint for Electron startup synchronization.
    """
    return {"status": "ok"}

@app.get("/settings")
async def get_settings():
    """
    Returns current configuration status and masked keys.
    """
    return {
        "gemini_api_key": mask_key(config_manager.get("gemini_api_key")),
        "serper_api_key": mask_key(config_manager.get("serper_api_key")),
        "google_client_id": config_manager.get("google_client_id") or "",
        "google_client_secret": mask_key(config_manager.get("google_client_secret")),
        "voice_enabled": config_manager.get("voice_enabled"),
        "developer_mode": config_manager.get("developer_mode"),
        "research_enabled": config_manager.get("research_enabled"),
        "theme": config_manager.get("theme") or "dark",
        "active_personality": "alfred",
        "language": config_manager.get("language") or "tenglish",
        "proactive_enabled": proactive_engine.is_enabled(),
        "proactive_idle_minutes": config_manager.get("proactive_idle_minutes") or 45,
        "proactive_cooldown_minutes": config_manager.get("proactive_cooldown_minutes") or 60,
        "gemini_configured": bool(config_manager.get("gemini_api_key")),
        "serper_configured": bool(config_manager.get("serper_api_key")),
        "google_oauth_configured": bool(config_manager.get("google_client_id") and config_manager.get("google_client_secret"))
    }

@app.get("/settings/raw-keys")
async def get_raw_keys():
    """
    Returns unmasked secrets for local client consumption (WebSocket, etc.).
    """
    return {
        "gemini_api_key": config_manager.get("gemini_api_key") or "",
        "serper_api_key": config_manager.get("serper_api_key") or ""
    }

@app.post("/settings/update")
async def update_settings(req: SettingsUpdateRequest):
    """
    Bulk updates configuration settings atomically.
    """
    for key, val in req.dict(exclude_unset=True).items():
        if val is not None:
            # Handle masking preservation: if it contains asterisks, don't overwrite
            if isinstance(val, str) and "*" in val:
                continue
            config_manager.set(key, val)
    
    success = config_manager.save()
    if not success:
        raise HTTPException(status_code=500, detail="Failed to save settings atomically.")
    return {"success": True}

@app.post("/settings/language")
async def set_language(req: SetLanguageRequest):
    """
    Switches active language ('tenglish' or 'english').
    """
    success, err = pm.set_active_language(req.language)
    if not success:
        raise HTTPException(status_code=400, detail=err)
    return {"success": True, "language": req.language}

@app.post("/settings/test")
async def test_settings_connection(req: TestKeyRequest):
    """
    Tests live connectivity using a provided API key.
    """
    provider = req.provider.strip().lower()
    api_key = req.api_key.strip()
    
    if "*" in api_key:
        if provider == "gemini":
            api_key = config_manager.get("gemini_api_key")
        elif provider == "serper":
            api_key = config_manager.get("serper_api_key")
            
    if not api_key:
        return {"success": False, "provider": provider, "error": "API Key is empty."}
        
    success = False
    if provider == "gemini":
        success = test_gemini_key(api_key)
    elif provider == "serper":
        success = test_serper_key(api_key)
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported provider: {provider}")
        
    return {
        "success": success,
        "provider": provider
    }

from research.research_manager import get_status

@app.get("/schemas")
async def get_schemas():
    """
    Exposes tool registry schemas, risk ratings, and metadata configurations.
    """
    return {
        "schemas": GEMINI_TOOL_SCHEMAS,
        "risks": TOOL_RISK_CLASSIFICATION,
        "metadata": TOOL_METADATA
    }

@app.get("/research/status")
async def get_research_status():
    """
    Returns the current progress status of the research engine.
    """
    status = get_status()
    return {
        "state": status,
        "status": status
    }

@app.post("/tool")
async def execute_tool(req: ToolRequest):
    """
    Executes a requested desktop tool securely.
    """
    # Verify request body
    if not req.tool:
        raise HTTPException(status_code=400, detail="Field 'tool' (tool name) is required.")

    # Dispatch to the dispatcher
    proactive_engine.touch("tool_execution")
    response = dispatch_tool(req.tool, req.args)
    return response

@app.get("/memory/context")
async def get_memory_context_endpoint():
    """
    Returns the dynamic system instructions memory context summary.
    """
    try:
        return get_memory_context()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load memory context: {str(e)}")

@app.post("/memory/process-message")
async def process_message_endpoint(req: MessageProcessRequest):
    """
    Processes finalized message for automatic memory classification.
    """
    try:
        proactive_engine.touch("user_message")
        return process_incoming_message_for_memory(req.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process message for memory: {str(e)}")

@app.get("/personalities")
async def get_personalities():
    """
    Returns all personalities (built-in + custom).
    """
    try:
        return pm.list_personalities()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/personalities/active")
async def get_active_personality():
    """
    Returns active personality details.
    """
    try:
        return pm.get_active_personality()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/personalities/active")
async def set_active_personality(req: SetActivePersonalityRequest):
    """
    Sets active personality (locked to Alfred).
    """
    pm.set_active_personality("alfred")
    return {"success": True, "active_personality": "alfred"}

@app.post("/personalities/create")
async def create_personality(req: PersonalityCreateUpdateRequest):
    """Deprecated: Custom personalities are retired."""
    raise HTTPException(status_code=400, detail="Custom personalities have been retired. Alfred is the sole companion.")

@app.post("/personalities/update")
async def update_personality(req: PersonalityCreateUpdateRequest):
    """Deprecated: Custom personalities are retired."""
    raise HTTPException(status_code=400, detail="Custom personalities have been retired. Alfred is the sole companion.")

@app.post("/personalities/delete")
async def delete_personality(req: SetActivePersonalityRequest):
    """Deprecated: Custom personalities are retired."""
    raise HTTPException(status_code=400, detail="Custom personalities have been retired. Alfred is the sole companion.")

@app.get("/personalities/active/prompt")
async def get_active_prompt(language: Optional[str] = None):
    """
    Returns the dynamically compiled prompt instructions (System Prompt + Rules + User Memory + Language Directive).
    """
    try:
        prompt_str = pm.build_active_prompt(override_lang=language)
        return {"prompt": prompt_str, "language": language or pm.get_active_language()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Notes Endpoints
@app.get("/notes")
async def get_notes():
    """Lists all saved notes."""
    try:
        return {"success": True, "notes": list_all_notes()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list notes: {str(e)}")

@app.get("/notes/content")
async def get_note_content(filename: str):
    """Retrieves full note content by filename."""
    res = read_note_content(filename)
    if not res["success"]:
        raise HTTPException(status_code=404, detail=res["message"])
    return res

@app.post("/notes")
async def create_note(req: NoteCreateRequest):
    """Creates a new note."""
    res = save_markdown_note(req.title, req.content)
    if not res["success"]:
        raise HTTPException(status_code=500, detail=res["message"])
    return res

@app.post("/notes/update")
async def update_note(req: NoteUpdateRequest):
    """Updates an existing note."""
    res = update_markdown_note(req.filename, req.title, req.content)
    if not res["success"]:
        raise HTTPException(status_code=500, detail=res["message"])
    return res

@app.post("/notes/delete")
async def delete_note(req: NoteDeleteRequest):
    """Deletes a note."""
    res = delete_markdown_note(req.filename)
    if not res["success"]:
        raise HTTPException(status_code=500, detail=res["message"])
    return res

# Reminders Endpoints
@app.get("/reminders")
async def get_reminders_endpoint():
    """Lists active scheduled reminders."""
    try:
        return {"success": True, "reminders": list_reminders(include_completed=False)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list reminders: {str(e)}")

@app.post("/reminders")
async def create_reminder(req: ReminderCreateRequest):
    """Creates a new scheduled reminder or autonomous task."""
    res = add_reminder(
        datetime_str=req.datetime,
        note=req.note,
        category=req.category or "general",
        recurrence=req.recurrence,
        action_type=req.action_type or "reminder",
        action_payload=req.action_payload
    )
    if not res["success"]:
        raise HTTPException(status_code=400, detail=res["message"])
    return res

@app.post("/reminders/delete")
async def delete_reminder_endpoint(req: ReminderDeleteRequest):
    """Deletes a scheduled reminder."""
    res = delete_reminder(req.id)
    if not res["success"]:
        raise HTTPException(status_code=404, detail=res["message"])
    return res

@app.post("/reminders/complete")
async def complete_reminder_endpoint(req: ReminderDeleteRequest):
    """Marks a reminder as completed."""
    res = complete_reminder(req.id)
    if not res["success"]:
        raise HTTPException(status_code=404, detail=res["message"])
    return res

# 6. Proactive Behavior Endpoints
@app.get("/proactive/status", response_model=ProactiveStatusResponse)
async def get_proactive_status():
    """Returns the current real-time state of the proactive behavior engine."""
    return proactive_engine.get_status()

@app.post("/proactive/touch")
async def proactive_touch(req: ProactiveTouchRequest = ProactiveTouchRequest()):
    """Records user interaction (typing, speaking, clicking) to reset idle counter."""
    proactive_engine.touch(activity_type=req.activity_type or "user_input")
    return {"success": True, "idle_seconds": proactive_engine.get_idle_seconds()}

@app.get("/proactive/check")
async def check_proactive_opportunity(force: bool = False):
    """
    Checks if an unprompted proactive initiation (inactivity or memory) is ready.
    If force=True, evaluates immediately regardless of idle time.
    """
    candidate = proactive_engine.check_for_candidate(force=force)
    return {
        "ready": candidate is not None,
        "candidate": candidate.dict() if candidate else None
    }

@app.post("/proactive/feedback")
async def proactive_feedback(req: ProactiveFeedbackRequest):
    """
    Records user reaction to a proactive nudge:
    - 'accepted': User clicked to listen to Meiko speak
    - 'dismissed': User swiped/closed nudge
    - 'snoozed': User asked to remind later (15 mins)
    """
    result = proactive_engine.handle_feedback(req.candidate_id, req.action)
    return result

@app.post("/proactive/settings")
async def update_proactive_settings(req: ProactiveSettingsUpdateRequest):
    """Updates proactive behavior configuration."""
    if req.proactive_enabled is not None:
        config_manager.set("proactive_enabled", req.proactive_enabled)
    if req.proactive_idle_minutes is not None:
        config_manager.set("proactive_idle_minutes", max(1, req.proactive_idle_minutes))
    if req.proactive_cooldown_minutes is not None:
        config_manager.set("proactive_cooldown_minutes", max(1, req.proactive_cooldown_minutes))
    success = config_manager.save()
    if not success:
        raise HTTPException(status_code=500, detail="Failed to save proactive settings.")
    return {"success": True, "status": proactive_engine.get_status()}

# ─────────────────────────────────────────────────
# 7. Presentation Mode Endpoints
# ─────────────────────────────────────────────────

class PresentationJumpRequest(BaseModel):
    step_index: int

@app.post("/presentation/start")
async def presentation_start():
    """Activates presentation mode, loading the default demo script."""
    result = presentation_engine.start()
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to start presentation"))
    return result

@app.post("/presentation/stop")
async def presentation_stop():
    """Deactivates presentation mode and restores normal operation."""
    result = presentation_engine.stop()
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to stop presentation"))
    return result

@app.get("/presentation/status")
async def presentation_status():
    """Returns the current presentation state for frontend polling."""
    return presentation_engine.get_status()

@app.post("/presentation/next")
async def presentation_next():
    """Advances to the next demo step."""
    result = presentation_engine.next_step()
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Cannot advance step"))
    return result

@app.post("/presentation/prev")
async def presentation_prev():
    """Goes back to the previous demo step."""
    result = presentation_engine.prev_step()
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Cannot go back"))
    return result

@app.post("/presentation/jump")
async def presentation_jump(req: PresentationJumpRequest):
    """Jumps to a specific demo step by index."""
    result = presentation_engine.jump_to(req.step_index)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Invalid step"))
    return result

@app.post("/presentation/qa")
async def presentation_qa_toggle():
    """Toggles Q&A mode on/off during a presentation."""
    result = presentation_engine.toggle_qa()
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Cannot toggle Q&A"))
    return result

@app.get("/auth/status")
async def auth_status():
    """Returns the Google connection state and user email."""
    creds = load_token()
    if not creds:
        return {"connected": False, "email": None}
    
    email = get_connected_email(creds)
    return {
        "connected": True,
        "email": email or "Connected Google Account"
    }

@app.get("/auth/login")
async def auth_login(request: Request):
    """Generates and returns the Google authorization URL."""
    try:
        # Dynamically build redirect_uri based on caller hostname (127.0.0.1 or localhost)
        host = request.headers.get("host", "127.0.0.1:8000")
        redirect_uri = f"http://{host}/auth/callback"
        url = get_login_url(redirect_uri)
        return {"url": url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OAuth initialization failed: {str(e)}")

SUCCESS_HTML = """
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <title>Google Authentication Successful</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;600;700&family=Space+Grotesk:wght@700&display=swap" rel="stylesheet">
  <style>
    body {
      background-color: #090a0f;
      color: #f0f3f8;
      font-family: 'Outfit', sans-serif;
      height: 100vh;
      display: flex;
      justify-content: center;
      align-items: center;
      margin: 0;
      background-image: 
        radial-gradient(at 0% 0%, rgba(171, 71, 188, 0.08) 0px, transparent 50%),
        radial-gradient(at 100% 100%, rgba(0, 245, 255, 0.08) 0px, transparent 50%);
    }
    .card {
      background: rgba(18, 20, 29, 0.6);
      backdrop-filter: blur(16px);
      border: 1px solid rgba(255, 255, 255, 0.07);
      border-radius: 24px;
      padding: 40px;
      text-align: center;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.5), 0 0 30px rgba(0, 245, 255, 0.05);
      width: 420px;
      max-width: 90%;
    }
    .icon {
      font-size: 3rem;
      color: #00f5ff;
      text-shadow: 0 0 15px rgba(0, 245, 255, 0.4);
      margin-bottom: 20px;
    }
    h1 {
      font-family: 'Space Grotesk', sans-serif;
      font-size: 1.5rem;
      margin-bottom: 12px;
      letter-spacing: 0.5px;
    }
    p {
      color: #94a3b8;
      font-size: 0.95rem;
      line-height: 1.6;
      margin-bottom: 28px;
    }
    .btn {
      display: inline-block;
      background: linear-gradient(135deg, #00f5ff 0%, #ab47bc 100%);
      color: #000;
      font-weight: 700;
      text-decoration: none;
      padding: 12px 32px;
      border-radius: 30px;
      box-shadow: 0 4px 15px rgba(0, 245, 255, 0.25);
      transition: all 0.3s ease;
    }
    .btn:hover {
      transform: translateY(-2px);
      box-shadow: 0 6px 20px rgba(0, 245, 255, 0.35);
    }
  </style>
</head>
<body>
  <div class="card">
    <div class="icon">✓</div>
    <h1>Google Account Connected</h1>
    <p id="msg">Your Google Account (Gmail & Google Calendar) has been linked successfully!<br>You can now simply close this browser tab and return to Alfred.</p>
    <a href="javascript:void(0)" class="btn" onclick="window.close(); setTimeout(function(){ document.getElementById('msg').innerHTML='<strong>Tab cannot be closed automatically by browser security.<br>Please close this tab manually and switch back to Alfred.</strong>'; }, 300);">Close Tab</a>
  </div>
</body>
</html>
"""

ERROR_HTML = """
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <title>Google Authentication Failed</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;600;700&family=Space+Grotesk:wght@700&display=swap" rel="stylesheet">
  <style>
    body {
      background-color: #090a0f;
      color: #f0f3f8;
      font-family: 'Outfit', sans-serif;
      height: 100vh;
      display: flex;
      justify-content: center;
      align-items: center;
      margin: 0;
      background-image: 
        radial-gradient(at 0% 0%, rgba(171, 71, 188, 0.08) 0px, transparent 50%),
        radial-gradient(at 100% 100%, rgba(0, 245, 255, 0.08) 0px, transparent 50%);
    }
    .card {
      background: rgba(18, 20, 29, 0.6);
      backdrop-filter: blur(16px);
      border: 1px solid rgba(255, 255, 255, 0.07);
      border-radius: 24px;
      padding: 40px;
      text-align: center;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.5), 0 0 30px rgba(0, 245, 255, 0.05);
      width: 420px;
      max-width: 90%;
    }
    .icon {
      font-size: 3rem;
      color: #ef4444;
      text-shadow: 0 0 15px rgba(239, 68, 68, 0.4);
      margin-bottom: 20px;
    }
    h1 {
      font-family: 'Space Grotesk', sans-serif;
      font-size: 1.5rem;
      margin-bottom: 12px;
      letter-spacing: 0.5px;
    }
    p {
      color: #94a3b8;
      font-size: 0.95rem;
      line-height: 1.6;
      margin-bottom: 28px;
    }
    .btn {
      display: inline-block;
      background: rgba(255, 255, 255, 0.08);
      border: 1px solid rgba(255, 255, 255, 0.07);
      color: #f0f3f8;
      font-weight: 700;
      text-decoration: none;
      padding: 12px 32px;
      border-radius: 30px;
      transition: all 0.3s ease;
    }
    .btn:hover {
      background: #f0f3f8;
      color: #000;
      transform: translateY(-2px);
    }
  </style>
</head>
<body>
  <div class="card">
    <div class="icon">✗</div>
    <h1>Connection Failed</h1>
    <p>We were unable to link your Google Account.<br>{error_detail}</p>
    <a href="#" class="btn" onclick="window.close()">Close Window</a>
  </div>
</body>
</html>
"""

@app.get("/auth/callback")
async def auth_callback(request: Request, code: str = None, state: str = None, error: str = None):
    """Callback landing endpoint from Google OAuth login flow."""
    if error:
        return HTMLResponse(content=ERROR_HTML.format(error_detail=error))
    if not code:
        raise HTTPException(status_code=400, detail="Authorization code missing.")
    if not state:
        raise HTTPException(status_code=400, detail="State parameter is missing from OAuth callback.")
    
    # Re-build matching redirect_uri using host header
    host = request.headers.get("host", "127.0.0.1:8000")
    redirect_uri = f"http://{host}/auth/callback"
    
    success = handle_callback_code(code, state, redirect_uri)
    if success:
        return HTMLResponse(content=SUCCESS_HTML)
    else:
        return HTMLResponse(content=ERROR_HTML.format(error_detail="Code exchange failed."))

@app.post("/auth/disconnect")
async def auth_disconnect():
    """Disconnects the connected Google Account by deleting token.json."""
    success = delete_token()
    return {"success": success}

# =====================================================================
# Super Brain Endpoints
# =====================================================================

@app.get("/reminders/notifications")
async def get_reminder_notifications():
    """Returns and flushes queued reminder notifications triggered in the background."""
    from brain.reminder_scheduler import get_reminder_scheduler
    notifications = get_reminder_scheduler().get_pending_notifications(clear=True)
    return {"success": True, "notifications": notifications}

@app.get("/brain/stats")
async def get_brain_stats():
    """Returns statistics on stored memories, notes, entities, and active reminders."""
    from brain.brain_db import get_db
    conn = get_db().get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM memories")
    mem_count = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM notes WHERE archived = 0")
    notes_count = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM entities")
    entities_count = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM entity_relations")
    relations_count = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM reminders WHERE completed = 0")
    reminders_count = cur.fetchone()[0]
    return {
        "success": True,
        "stats": {
            "memories": mem_count,
            "notes": notes_count,
            "entities": entities_count,
            "relations": relations_count,
            "active_reminders": reminders_count
        }
    }

@app.get("/brain/entities")
async def get_brain_entities(limit: int = 25, type: Optional[str] = None):
    """Retrieves top entities in the Knowledge Graph."""
    from brain.knowledge_graph import get_knowledge_graph
    kg = get_knowledge_graph()
    entities = kg.get_top_entities(limit=limit, entity_type=type)
    return {"success": True, "entities": entities}

@app.get("/brain/search")
async def brain_search(q: str, limit: int = 10):
    """Deep search across all memories, notes, and entities simultaneously."""
    from brain.retrieval_engine import get_retrieval_engine
    retrieval = get_retrieval_engine()
    results = retrieval.search_all(query=q, limit=limit)
    return {"success": True, "results": results}

@app.get("/brain/graph")
async def get_brain_graph(max_nodes: int = 500):
    """Compiles the full interconnected knowledge network for interactive visualizer."""
    from brain.brain_graph_exporter import get_brain_graph_data
    data = get_brain_graph_data(max_nodes=max_nodes)
    return {"success": True, "graph": data}

# =====================================================================
# Google Calendar Endpoints
# =====================================================================

@app.get("/calendar/calendars")
async def api_get_calendar_calendars():
    """Returns list of calendars accessible to user."""
    res = get_calendar_calendars()
    if not res.get("success"):
        status_code = 401 if res.get("error") == "auth_required" else 400
        raise HTTPException(status_code=status_code, detail=res.get("message"))
    return res

@app.get("/calendar/events")
async def api_get_calendar_events(
    calendar_id: str = "primary",
    time_min: Optional[str] = None,
    time_max: Optional[str] = None,
    max_results: int = 15,
    query: Optional[str] = None
):
    """Retrieves events within a time range from Google Calendar."""
    res = get_calendar_events(
        calendar_id=calendar_id,
        time_min=time_min,
        time_max=time_max,
        max_results=max_results,
        query=query
    )
    if not res.get("success"):
        status_code = 401 if res.get("error") == "auth_required" else 400
        raise HTTPException(status_code=status_code, detail=res.get("message"))
    return res

@app.post("/calendar/events")
async def api_create_calendar_event(req: CalendarEventCreateRequest):
    """Creates a new calendar event and syncs to Super Brain."""
    res = create_calendar_event(
        summary=req.summary,
        start_time=req.start_time,
        end_time=req.end_time,
        description=req.description or "",
        location=req.location or "",
        attendees=req.attendees,
        calendar_id=req.calendar_id or "primary",
        sync_to_reminders=req.sync_to_reminders if req.sync_to_reminders is not None else True
    )
    if not res.get("success"):
        status_code = 401 if res.get("error") == "auth_required" else 400
        raise HTTPException(status_code=status_code, detail=res.get("message"))
    return res

@app.patch("/calendar/events")
async def api_update_calendar_event(req: CalendarEventUpdateRequest):
    """Updates an existing Google Calendar event."""
    res = update_calendar_event(
        event_id=req.event_id,
        summary=req.summary,
        start_time=req.start_time,
        end_time=req.end_time,
        description=req.description,
        location=req.location,
        attendees=req.attendees,
        calendar_id=req.calendar_id or "primary"
    )
    if not res.get("success"):
        status_code = 401 if res.get("error") == "auth_required" else 400
        raise HTTPException(status_code=status_code, detail=res.get("message"))
    return res

@app.delete("/calendar/events/{event_id}")
async def api_delete_calendar_event(event_id: str, calendar_id: str = "primary"):
    """Deletes an event from Google Calendar by ID."""
    res = delete_calendar_event(event_id=event_id, calendar_id=calendar_id)
    if not res.get("success"):
        status_code = 401 if res.get("error") == "auth_required" else 400
        raise HTTPException(status_code=status_code, detail=res.get("message"))
    return res

@app.post("/calendar/free-time")
async def api_find_free_time(req: CalendarFreeTimeRequest):
    """Calculates available free time slots across calendars."""
    res = find_free_time(
        time_min=req.time_min,
        time_max=req.time_max,
        duration_minutes=req.duration_minutes or 30,
        calendar_ids=req.calendar_ids
    )
    if not res.get("success"):
        status_code = 401 if res.get("error") == "auth_required" else 400
        raise HTTPException(status_code=status_code, detail=res.get("message"))
    return res

# =====================================================================
# Browser Control Endpoints
# =====================================================================

@app.get("/browser/state")
async def api_get_browser_state():
    """Returns current active browser state (URL, title, tabs, task state)."""
    try:
        from browser.browser_manager import get_browser_manager
        mgr = get_browser_manager()
        return {"success": True, "state": mgr.get_state()}
    except Exception as e:
        return {"success": False, "message": str(e), "state": {}}

@app.get("/browser/screenshot")
async def api_get_browser_screenshot(full_page: bool = False):
    """Captures and returns the latest browser page screenshot in base64."""
    try:
        from browser.browser_manager import get_browser_manager
        mgr = get_browser_manager()
        res = mgr.take_screenshot(full_page=full_page)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Screenshot error: {str(e)}")

@app.post("/browser/close")
async def api_close_browser():
    """Closes any active browser session."""
    try:
        from browser.browser_tools import browser_close
        return browser_close()
    except Exception as e:
        return {"success": False, "message": str(e)}

if __name__ == "__main__":
    import uvicorn
    is_prod = os.environ.get("MEIKO_PROD") == "1"
    reload_dev = bool(config_manager.get("developer_mode")) and not is_prod
    
    if reload_dev:
        uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
    else:
        uvicorn.run(app, host="127.0.0.1", port=8000, reload=False)
