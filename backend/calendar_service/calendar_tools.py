import datetime
from typing import Dict, Any, List, Optional
from googleapiclient.errors import HttpError
from .calendar_client import (
    get_calendar_service,
    CalendarClientError,
    CalendarAuthRequiredError,
    get_local_timezone_str
)

def _get_local_tz():
    """Returns local system timezone."""
    return datetime.datetime.now().astimezone().tzinfo

def _parse_and_format_iso(dt_input: Optional[str], default_dt: Optional[datetime.datetime] = None) -> str:
    """
    Parses a date/time string into a full ISO 8601 string with local timezone offset.
    If naive, applies local system timezone.
    """
    if not dt_input:
        if default_dt:
            dt = default_dt
        else:
            dt = datetime.datetime.now(tz=_get_local_tz())
    elif isinstance(dt_input, datetime.datetime):
        dt = dt_input
    else:
        s = str(dt_input).strip()
        # Handle date only (YYYY-MM-DD)
        if len(s) == 10 and s.count("-") == 2:
            s += "T00:00:00"
        s = s.replace(" ", "T")
        try:
            dt = datetime.datetime.fromisoformat(s)
        except Exception:
            for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
                try:
                    dt = datetime.datetime.strptime(s, fmt)
                    break
                except ValueError:
                    pass
            else:
                raise ValueError(f"Could not parse datetime: '{dt_input}'. Use format YYYY-MM-DDTHH:MM:SS.")

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=_get_local_tz())

    return dt.isoformat()

def get_calendar_calendars() -> Dict[str, Any]:
    """
    Fetches the list of all calendars accessible to the user.
    Returns calendar IDs, summary names, access roles, and primary indicator.
    """
    try:
        service = get_calendar_service()
        calendar_list = service.calendarList().list().execute()
        items = calendar_list.get("items", [])
        
        calendars = []
        for cal in items:
            calendars.append({
                "id": cal.get("id"),
                "summary": cal.get("summary", "Untitled Calendar"),
                "description": cal.get("description", ""),
                "timeZone": cal.get("timeZone"),
                "primary": cal.get("primary", False),
                "accessRole": cal.get("accessRole")
            })
            
        return {
            "success": True,
            "calendars": calendars,
            "count": len(calendars),
            "message": f"Found {len(calendars)} calendar(s)."
        }
    except CalendarAuthRequiredError as e:
        return {"success": False, "error": "auth_required", "message": str(e)}
    except HttpError as e:
        return {"success": False, "error": f"Google API Error: {e.status_code}", "message": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e), "message": f"Failed to retrieve calendars: {str(e)}"}

def get_calendar_events(
    calendar_id: str = "primary",
    time_min: Optional[str] = None,
    time_max: Optional[str] = None,
    max_results: int = 15,
    query: Optional[str] = None
) -> Dict[str, Any]:
    """
    Retrieves upcoming calendar events from a specified calendar.
    
    Args:
        calendar_id: ID of the calendar ('primary' by default).
        time_min: Start of time window (ISO 8601 or YYYY-MM-DDTHH:MM:SS). Defaults to current time.
        time_max: Optional end of time window (ISO 8601 or YYYY-MM-DDTHH:MM:SS).
        max_results: Maximum events to return (default 15).
        query: Optional text search term to filter event summaries/descriptions.
    """
    try:
        service = get_calendar_service()
        
        # Default time_min to now in local timezone if not provided
        formatted_time_min = _parse_and_format_iso(time_min)
        formatted_time_max = _parse_and_format_iso(time_max) if time_max else None
        
        req_params: Dict[str, Any] = {
            "calendarId": calendar_id,
            "timeMin": formatted_time_min,
            "maxResults": max_results,
            "singleEvents": True,
            "orderBy": "startTime"
        }
        if formatted_time_max:
            req_params["timeMax"] = formatted_time_max
        if query:
            req_params["q"] = query.strip()
            
        events_result = service.events().list(**req_params).execute()
        items = events_result.get("items", [])
        
        formatted_events = []
        for event in items:
            start = event.get("start", {}).get("dateTime") or event.get("start", {}).get("date")
            end = event.get("end", {}).get("dateTime") or event.get("end", {}).get("date")
            
            attendees = [
                a.get("email") for a in event.get("attendees", [])
                if a.get("email")
            ]
            
            formatted_events.append({
                "id": event.get("id"),
                "summary": event.get("summary", "(No Title)"),
                "start": start,
                "end": end,
                "status": event.get("status"),
                "location": event.get("location", ""),
                "description": event.get("description", ""),
                "attendees": attendees,
                "htmlLink": event.get("htmlLink")
            })
            
        return {
            "success": True,
            "events": formatted_events,
            "count": len(formatted_events),
            "calendar_id": calendar_id,
            "time_min": formatted_time_min,
            "time_max": formatted_time_max,
            "message": f"Retrieved {len(formatted_events)} event(s) from calendar '{calendar_id}'."
        }
    except CalendarAuthRequiredError as e:
        return {"success": False, "error": "auth_required", "message": str(e)}
    except HttpError as e:
        return {"success": False, "error": f"Google API Error: {e.status_code}", "message": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e), "message": f"Failed to retrieve events: {str(e)}"}

def create_calendar_event(
    summary: str,
    start_time: str,
    end_time: str,
    description: str = "",
    location: str = "",
    attendees: Optional[List[str]] = None,
    calendar_id: str = "primary",
    sync_to_reminders: bool = True
) -> Dict[str, Any]:
    """
    Creates a new event on Google Calendar and optionally syncs it with the companion's BrainDB.
    
    Args:
        summary: Title/headline of the event.
        start_time: Start time (e.g. "2026-09-09T14:00:00" or ISO 8601).
        end_time: End time (e.g. "2026-09-09T15:00:00" or ISO 8601).
        description: Optional notes or description.
        location: Optional physical address or meeting link.
        attendees: Optional list of guest email addresses.
        calendar_id: Target calendar (default 'primary').
        sync_to_reminders: Whether to automatically schedule a companion reminder in BrainDB.
    """
    if not summary or not summary.strip():
        return {"success": False, "message": "Event summary/title is required."}
    if not start_time or not end_time:
        return {"success": False, "message": "Both start_time and end_time are required."}

    try:
        service = get_calendar_service()
        local_tz_str = get_local_timezone_str()
        
        iso_start = _parse_and_format_iso(start_time)
        iso_end = _parse_and_format_iso(end_time)
        
        event_body: Dict[str, Any] = {
            "summary": summary.strip(),
            "description": description.strip() if description else "",
            "location": location.strip() if location else "",
            "start": {
                "dateTime": iso_start,
                "timeZone": local_tz_str
            },
            "end": {
                "dateTime": iso_end,
                "timeZone": local_tz_str
            }
        }
        
        if attendees:
            event_body["attendees"] = [{"email": a.strip()} for a in attendees if a and "@" in a]
            
        created_event = service.events().insert(
            calendarId=calendar_id,
            body=event_body
        ).execute()
        
        event_id = created_event.get("id")
        html_link = created_event.get("htmlLink")

        # Integration with Super Brain / Reminders SQLite
        reminder_sync_result = None
        if sync_to_reminders:
            try:
                from notes.reminder_manager import add_reminder
                reminder_note = f"Calendar Event: {summary.strip()}"
                if location:
                    reminder_note += f" at {location.strip()}"
                reminder_sync_result = add_reminder(
                    datetime_str=iso_start,
                    note=reminder_note,
                    category="calendar",
                    location=location.strip() if location else None,
                    action_type="calendar_alert",
                    action_payload={"event_id": event_id, "summary": summary.strip(), "link": html_link}
                )
            except Exception as e:
                reminder_sync_result = {"success": False, "error": str(e)}

        return {
            "success": True,
            "event_id": event_id,
            "summary": summary.strip(),
            "start": iso_start,
            "end": iso_end,
            "location": location,
            "link": html_link,
            "brain_reminder_synced": bool(reminder_sync_result and reminder_sync_result.get("success")),
            "message": f"Event '{summary.strip()}' successfully scheduled on {iso_start}."
        }
    except CalendarAuthRequiredError as e:
        return {"success": False, "error": "auth_required", "message": str(e)}
    except HttpError as e:
        return {"success": False, "error": f"Google API Error: {e.status_code}", "message": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e), "message": f"Failed to create event: {str(e)}"}

def update_calendar_event(
    event_id: str,
    summary: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    description: Optional[str] = None,
    location: Optional[str] = None,
    attendees: Optional[List[str]] = None,
    calendar_id: str = "primary"
) -> Dict[str, Any]:
    """
    Updates an existing Google Calendar event by ID.
    
    Args:
        event_id: Unique ID of the event to update.
        summary: New title (optional).
        start_time: New start time (optional).
        end_time: New end time (optional).
        description: New description (optional).
        location: New location (optional).
        attendees: New list of attendee emails (optional).
        calendar_id: Target calendar (default 'primary').
    """
    if not event_id or not event_id.strip():
        return {"success": False, "message": "event_id is required."}

    try:
        service = get_calendar_service()
        local_tz_str = get_local_timezone_str()
        
        # Retrieve existing event
        event = service.events().get(calendarId=calendar_id, eventId=event_id.strip()).execute()
        
        if summary is not None:
            event["summary"] = summary.strip()
        if description is not None:
            event["description"] = description.strip()
        if location is not None:
            event["location"] = location.strip()
        if start_time is not None:
            iso_start = _parse_and_format_iso(start_time)
            event["start"] = {"dateTime": iso_start, "timeZone": local_tz_str}
        if end_time is not None:
            iso_end = _parse_and_format_iso(end_time)
            event["end"] = {"dateTime": iso_end, "timeZone": local_tz_str}
        if attendees is not None:
            event["attendees"] = [{"email": a.strip()} for a in attendees if a and "@" in a]
            
        updated_event = service.events().update(
            calendarId=calendar_id,
            eventId=event_id.strip(),
            body=event
        ).execute()
        
        return {
            "success": True,
            "event_id": updated_event.get("id"),
            "summary": updated_event.get("summary"),
            "start": updated_event.get("start", {}).get("dateTime") or updated_event.get("start", {}).get("date"),
            "end": updated_event.get("end", {}).get("dateTime") or updated_event.get("end", {}).get("date"),
            "location": updated_event.get("location", ""),
            "link": updated_event.get("htmlLink"),
            "message": f"Event '{updated_event.get('summary')}' successfully updated."
        }
    except CalendarAuthRequiredError as e:
        return {"success": False, "error": "auth_required", "message": str(e)}
    except HttpError as e:
        return {"success": False, "error": f"Google API Error: {e.status_code}", "message": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e), "message": f"Failed to update event: {str(e)}"}

def delete_calendar_event(
    event_id: str,
    calendar_id: str = "primary"
) -> Dict[str, Any]:
    """
    Deletes an event from Google Calendar.
    
    Args:
        event_id: ID of the event to delete.
        calendar_id: Target calendar (default 'primary').
    """
    if not event_id or not event_id.strip():
        return {"success": False, "message": "event_id is required."}

    try:
        service = get_calendar_service()
        service.events().delete(calendarId=calendar_id, eventId=event_id.strip()).execute()
        return {
            "success": True,
            "event_id": event_id.strip(),
            "calendar_id": calendar_id,
            "message": f"Event '{event_id.strip()}' was deleted successfully from calendar '{calendar_id}'."
        }
    except CalendarAuthRequiredError as e:
        return {"success": False, "error": "auth_required", "message": str(e)}
    except HttpError as e:
        return {"success": False, "error": f"Google API Error: {e.status_code}", "message": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e), "message": f"Failed to delete event: {str(e)}"}

def find_free_time(
    time_min: Optional[str] = None,
    time_max: Optional[str] = None,
    duration_minutes: int = 30,
    calendar_ids: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Finds available free time slots of at least duration_minutes between time_min and time_max.
    Queries the Google Calendar freebusy API to accurately account for existing meetings.
    
    Args:
        time_min: Window start (ISO 8601 string or YYYY-MM-DDTHH:MM:SS). Defaults to current time.
        time_max: Window end (ISO 8601 string or YYYY-MM-DDTHH:MM:SS). Defaults to 24 hours after time_min.
        duration_minutes: Minimum consecutive free minutes required (default 30).
        calendar_ids: List of calendar IDs to inspect for conflicts (default ['primary']).
    """
    try:
        service = get_calendar_service()
        
        # Calculate start and end windows
        now_dt = datetime.datetime.now(tz=_get_local_tz())
        if time_min:
            iso_min = _parse_and_format_iso(time_min)
            start_window_dt = datetime.datetime.fromisoformat(iso_min)
        else:
            start_window_dt = now_dt
            iso_min = start_window_dt.isoformat()

        if time_max:
            iso_max = _parse_and_format_iso(time_max)
            end_window_dt = datetime.datetime.fromisoformat(iso_max)
        else:
            end_window_dt = start_window_dt + datetime.timedelta(hours=24)
            iso_max = end_window_dt.isoformat()

        if end_window_dt <= start_window_dt:
            return {"success": False, "message": "time_max must be later than time_min."}

        target_cals = calendar_ids if calendar_ids and len(calendar_ids) > 0 else ["primary"]

        freebusy_query = {
            "timeMin": iso_min,
            "timeMax": iso_max,
            "timeZone": get_local_timezone_str(),
            "items": [{"id": cid} for cid in target_cals]
        }
        
        fb_result = service.freebusy().query(body=freebusy_query).execute()
        calendars_data = fb_result.get("calendars", {})
        
        # Aggregate all busy periods
        busy_intervals = []
        for cid, data in calendars_data.items():
            for busy in data.get("busy", []):
                b_start = datetime.datetime.fromisoformat(busy["start"])
                b_end = datetime.datetime.fromisoformat(busy["end"])
                busy_intervals.append((b_start, b_end))

        # Sort intervals by start time
        busy_intervals.sort(key=lambda x: x[0])

        # Merge overlapping or contiguous busy intervals
        merged_busy = []
        for interval in busy_intervals:
            if not merged_busy:
                merged_busy.append(interval)
            else:
                last_start, last_end = merged_busy[-1]
                cur_start, cur_end = interval
                if cur_start <= last_end:
                    merged_busy[-1] = (last_start, max(last_end, cur_end))
                else:
                    merged_busy.append(interval)

        # Invert busy intervals to find free intervals
        free_slots = []
        current_cursor = start_window_dt

        for b_start, b_end in merged_busy:
            # Clip to window bounds
            clamped_b_start = max(b_start, start_window_dt)
            clamped_b_end = min(b_end, end_window_dt)

            if clamped_b_start > current_cursor:
                slot_duration = (clamped_b_start - current_cursor).total_seconds() / 60.0
                if slot_duration >= duration_minutes:
                    free_slots.append({
                        "start": current_cursor.isoformat(),
                        "end": clamped_b_start.isoformat(),
                        "duration_minutes": int(slot_duration)
                    })
            current_cursor = max(current_cursor, clamped_b_end)

        # Trailing free window
        if current_cursor < end_window_dt:
            slot_duration = (end_window_dt - current_cursor).total_seconds() / 60.0
            if slot_duration >= duration_minutes:
                free_slots.append({
                    "start": current_cursor.isoformat(),
                    "end": end_window_dt.isoformat(),
                    "duration_minutes": int(slot_duration)
                })

        return {
            "success": True,
            "window_start": iso_min,
            "window_end": iso_max,
            "duration_requested_minutes": duration_minutes,
            "available_slots_count": len(free_slots),
            "free_slots": free_slots,
            "message": f"Found {len(free_slots)} available slot(s) of at least {duration_minutes} minutes."
        }
    except CalendarAuthRequiredError as e:
        return {"success": False, "error": "auth_required", "message": str(e)}
    except HttpError as e:
        return {"success": False, "error": f"Google API Error: {e.status_code}", "message": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e), "message": f"Failed to calculate free time: {str(e)}"}
