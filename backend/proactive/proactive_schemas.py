from pydantic import BaseModel, Field
from typing import Dict, Any, Optional

class ProactiveCandidate(BaseModel):
    id: str
    type: str  # "inactivity", "memory", "reminder"
    title: str
    prompt_for_ai: str
    preview_text: str
    timestamp: str
    metadata: Dict[str, Any] = Field(default_factory=dict)

class ProactiveStatusResponse(BaseModel):
    enabled: bool
    idle_seconds: float
    idle_threshold_seconds: float
    last_activity_time: str
    last_checkin_time: Optional[str] = None
    cooldown_remaining_seconds: float
    is_candidate_ready: bool
    candidate_type: Optional[str] = None

class ProactiveTouchRequest(BaseModel):
    activity_type: Optional[str] = "user_input"

class ProactiveCheckResponse(BaseModel):
    ready: bool
    candidate: Optional[ProactiveCandidate] = None

class ProactiveFeedbackRequest(BaseModel):
    candidate_id: str
    action: str  # "accepted", "dismissed", "snoozed"

class ProactiveSettingsUpdateRequest(BaseModel):
    proactive_enabled: Optional[bool] = None
    proactive_idle_minutes: Optional[int] = None
    proactive_cooldown_minutes: Optional[int] = None
