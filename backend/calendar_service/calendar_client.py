import os
from datetime import datetime, timezone
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from gmail.token_manager import load_token, save_token

class CalendarClientError(Exception):
    """General error for Google Calendar API interactions."""
    pass

class CalendarAuthRequiredError(CalendarClientError):
    """Raised when Google OAuth token is missing, expired without refresh, or lacking calendar scope."""
    pass

def get_local_timezone_str() -> str:
    """Returns the local system timezone name or formatted offset string."""
    try:
        local_tz = datetime.now().astimezone().tzinfo
        if local_tz:
            tz_name = getattr(local_tz, "key", None) or getattr(local_tz, "zone", None)
            if tz_name:
                return str(tz_name)
            offset = datetime.now().astimezone().strftime("%z")
            if len(offset) == 5:
                return f"UTC{offset[:3]}:{offset[3:]}"
    except Exception:
        pass
    return "UTC"

def get_calendar_service():
    """
    Builds and returns the Google Calendar API service client (v3).
    Auto-refreshes credentials if expired.
    Raises CalendarAuthRequiredError if credentials are not found or unusable.
    """
    creds = load_token()
    if not creds:
        raise CalendarAuthRequiredError(
            "Google Calendar is not connected. Please authenticate your Google account via Settings."
        )
    
    if creds.expired:
        if creds.refresh_token:
            try:
                creds.refresh(Request())
                save_token(creds)
            except Exception as e:
                raise CalendarAuthRequiredError(f"Failed to refresh Google session: {str(e)}")
        else:
            raise CalendarAuthRequiredError(
                "Google session expired and no refresh token is available. Please re-authenticate."
            )
            
    try:
        service = build('calendar', 'v3', credentials=creds)
        return service
    except Exception as e:
        raise CalendarClientError(f"Failed to build Google Calendar service client: {str(e)}")
