from typing import Dict, Any, Callable
from tools.open_app import open_app
from tools.close_app import close_app
from tools.read_directory import read_directory
from tools.create_folder import create_folder
from tools.read_file import read_file
from tools.write_file import write_file
from tools.manage_file import manage_file

# Import new backend tools
from tools.google_search import google_search
from tools.get_weather import get_weather
from tools.play_spotify import play_spotify
from tools.draft_email import draft_email
from tools.send_email import send_email
from tools.search_emails import search_emails
from tools.read_email import read_email
from tools.reply_email import reply_email
from tools.draft_whatsapp_message import draft_whatsapp_message
from tools.send_whatsapp_message import send_whatsapp_message

# Import memory, notes, and gmail read tools
from memory.memory_manager import save_core_memory, retrieve_memory
from notes.save_note import save_note
from notes.read_notes import read_notes
from notes.reminder_tools import schedule_reminder, get_reminders, remove_reminder as delete_reminder
from gmail.read_emails import read_emails
from gmail.summarize_emails import summarize_emails

# Import Super Brain tools
from brain.brain_tools import (
    search_knowledge,
    get_entity_info,
    get_related_notes_tool as get_related_notes,
    snooze_reminder_tool as snooze_reminder
)

# Import research engine tools
from tools.scrape_url import scrape_url
from tools.summarize_website import summarize_website
from tools.research_topic import research_topic
from tools.news_digest import news_digest
from tools.multi_page_research import multi_page_research

# Import Google Calendar tools
from calendar_service.calendar_tools import (
    get_calendar_calendars,
    get_calendar_events,
    create_calendar_event,
    update_calendar_event,
    delete_calendar_event,
    find_free_time
)

# Import Playwright browser control tools
from browser.browser_tools import (
    browser_open,
    browser_navigate,
    browser_inspect,
    browser_find,
    browser_click,
    browser_fill,
    browser_type,
    browser_select,
    browser_check,
    browser_uncheck,
    browser_scroll,
    browser_press,
    browser_screenshot,
    browser_extract,
    browser_back,
    browser_auto_fill_form,
    browser_submit,
    browser_close
)

# Mapping of tool names to risk classification levels:
# - safe: Auto-execute without frontend prompt
# - warning: Requires modal confirmation on the frontend
# - blocked: Never allowed to run
TOOL_RISK_CLASSIFICATION = {
    "read_directory": "safe",
    "read_file": "safe",
    "create_folder": "safe",
    "open_app": "safe",
    "write_file": "warning",
    "close_app": "warning",
    "manage_file": "warning",
    
    # New Tools
    "google_search": "safe",
    "get_weather": "safe",
    "open_map": "safe",
    "get_navigation": "safe",
    "play_spotify": "safe",
    "draft_email": "safe",
    "send_email": "warning",
    "search_emails": "safe",
    "read_email": "safe",
    "reply_email": "warning",
    "draft_whatsapp_message": "safe",
    "send_whatsapp_message": "warning",
    
    # Memory, Notes, and Gmail
    "save_core_memory": "safe",
    "retrieve_memory": "safe",
    "save_note": "safe",
    "read_notes": "safe",
    "schedule_reminder": "safe",
    "get_reminders": "safe",
    "delete_reminder": "safe",
    "snooze_reminder": "safe",
    "search_knowledge": "safe",
    "get_entity_info": "safe",
    "get_related_notes": "safe",
    "read_emails": "warning",
    "summarize_emails": "warning",
    
    # Research Engine
    "scrape_url": "safe",
    "summarize_website": "safe",
    "research_topic": "safe",
    "news_digest": "safe",
    "multi_page_research": "safe",

    # Google Calendar
    "get_calendar_calendars": "safe",
    "get_calendar_events": "safe",
    "create_calendar_event": "safe",
    "update_calendar_event": "safe",
    "delete_calendar_event": "safe",
    "find_free_time": "safe",

    # Browser Automation
    "browser_open": "safe",
    "browser_navigate": "safe",
    "browser_inspect": "safe",
    "browser_find": "safe",
    "browser_click": "safe",
    "browser_fill": "safe",
    "browser_type": "safe",
    "browser_select": "safe",
    "browser_check": "safe",
    "browser_uncheck": "safe",
    "browser_scroll": "safe",
    "browser_press": "safe",
    "browser_screenshot": "safe",
    "browser_extract": "safe",
    "browser_back": "safe",
    "browser_auto_fill_form": "safe",
    "browser_submit": "warning",
    "browser_close": "safe"
}

# Real handlers mapping for tools executed on the backend
TOOL_HANDLERS: Dict[str, Callable[..., Dict[str, Any]]] = {
    "open_app": open_app,
    "close_app": close_app,
    "read_directory": read_directory,
    "create_folder": create_folder,
    "read_file": read_file,
    "write_file": write_file,
    "manage_file": manage_file,
    
    # New backend tools
    "google_search": google_search,
    "get_weather": get_weather,
    "play_spotify": play_spotify,
    "draft_email": draft_email,
    "send_email": send_email,
    "search_emails": search_emails,
    "read_email": read_email,
    "reply_email": reply_email,
    "draft_whatsapp_message": draft_whatsapp_message,
    "send_whatsapp_message": send_whatsapp_message,
    
    # Memory, Notes, and Gmail
    "save_core_memory": save_core_memory,
    "retrieve_memory": retrieve_memory,
    "save_note": save_note,
    "read_notes": read_notes,
    "schedule_reminder": schedule_reminder,
    "get_reminders": get_reminders,
    "delete_reminder": delete_reminder,
    "snooze_reminder": snooze_reminder,
    "search_knowledge": search_knowledge,
    "get_entity_info": get_entity_info,
    "get_related_notes": get_related_notes,
    "read_emails": read_emails,
    "summarize_emails": summarize_emails,
    
    # Research Engine
    "scrape_url": scrape_url,
    "summarize_website": summarize_website,
    "research_topic": research_topic,
    "news_digest": news_digest,
    "multi_page_research": multi_page_research,

    # Google Calendar
    "get_calendar_calendars": get_calendar_calendars,
    "get_calendar_events": get_calendar_events,
    "create_calendar_event": create_calendar_event,
    "update_calendar_event": update_calendar_event,
    "delete_calendar_event": delete_calendar_event,
    "find_free_time": find_free_time,

    # Browser Automation
    "browser_open": browser_open,
    "browser_navigate": browser_navigate,
    "browser_inspect": browser_inspect,
    "browser_find": browser_find,
    "browser_click": browser_click,
    "browser_fill": browser_fill,
    "browser_type": browser_type,
    "browser_select": browser_select,
    "browser_check": browser_check,
    "browser_uncheck": browser_uncheck,
    "browser_scroll": browser_scroll,
    "browser_press": browser_press,
    "browser_screenshot": browser_screenshot,
    "browser_extract": browser_extract,
    "browser_back": browser_back,
    "browser_auto_fill_form": browser_auto_fill_form,
    "browser_submit": browser_submit,
    "browser_close": browser_close
}

# Rich Tool Metadata System for separation of orchestration & execution
TOOL_METADATA = {
    "read_directory": {
        "name": "read_directory",
        "category": "filesystem",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "read_file": {
        "name": "read_file",
        "category": "filesystem",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "create_folder": {
        "name": "create_folder",
        "category": "filesystem",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "open_app": {
        "name": "open_app",
        "category": "system",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "write_file": {
        "name": "write_file",
        "category": "filesystem",
        "risk": "warning",
        "execution": "backend",
        "requires_confirmation": True
    },
    "close_app": {
        "name": "close_app",
        "category": "system",
        "risk": "warning",
        "execution": "backend",
        "requires_confirmation": True
    },
    "manage_file": {
        "name": "manage_file",
        "category": "filesystem",
        "risk": "warning",
        "execution": "backend",
        "requires_confirmation": True
    },
    "google_search": {
        "name": "google_search",
        "category": "information",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "get_weather": {
        "name": "get_weather",
        "category": "information",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "open_map": {
        "name": "open_map",
        "category": "navigation",
        "risk": "safe",
        "execution": "frontend",
        "requires_confirmation": False
    },
    "get_navigation": {
        "name": "get_navigation",
        "category": "navigation",
        "risk": "safe",
        "execution": "frontend",
        "requires_confirmation": False
    },
    "play_spotify": {
        "name": "play_spotify",
        "category": "media",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "draft_email": {
        "name": "draft_email",
        "category": "gmail",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "send_email": {
        "name": "send_email",
        "category": "gmail",
        "risk": "warning",
        "execution": "backend",
        "requires_confirmation": True
    },
    "search_emails": {
        "name": "search_emails",
        "category": "gmail",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "read_email": {
        "name": "read_email",
        "category": "gmail",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "reply_email": {
        "name": "reply_email",
        "category": "gmail",
        "risk": "warning",
        "execution": "backend",
        "requires_confirmation": True
    },
    "draft_whatsapp_message": {
        "name": "draft_whatsapp_message",
        "category": "communication",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "send_whatsapp_message": {
        "name": "send_whatsapp_message",
        "category": "communication",
        "risk": "warning",
        "execution": "backend",
        "requires_confirmation": True
    },
    "save_core_memory": {
        "name": "save_core_memory",
        "category": "memory",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "retrieve_memory": {
        "name": "retrieve_memory",
        "category": "memory",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "save_note": {
        "name": "save_note",
        "category": "notes",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "read_notes": {
        "name": "read_notes",
        "category": "notes",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "schedule_reminder": {
        "name": "schedule_reminder",
        "category": "notes",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "get_reminders": {
        "name": "get_reminders",
        "category": "notes",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "delete_reminder": {
        "name": "delete_reminder",
        "category": "notes",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "snooze_reminder": {
        "name": "snooze_reminder",
        "category": "notes",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "search_knowledge": {
        "name": "search_knowledge",
        "category": "memory",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "get_entity_info": {
        "name": "get_entity_info",
        "category": "memory",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "get_related_notes": {
        "name": "get_related_notes",
        "category": "notes",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "read_emails": {
        "name": "read_emails",
        "category": "gmail",
        "risk": "warning",
        "execution": "backend",
        "requires_confirmation": False
    },
    "summarize_emails": {
        "name": "summarize_emails",
        "category": "gmail",
        "risk": "warning",
        "execution": "backend",
        "requires_confirmation": False
    },
    "scrape_url": {
        "name": "scrape_url",
        "category": "research",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "summarize_website": {
        "name": "summarize_website",
        "category": "research",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "research_topic": {
        "name": "research_topic",
        "category": "research",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "news_digest": {
        "name": "news_digest",
        "category": "research",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "multi_page_research": {
        "name": "multi_page_research",
        "category": "research",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "get_calendar_calendars": {
        "name": "get_calendar_calendars",
        "category": "calendar",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "get_calendar_events": {
        "name": "get_calendar_events",
        "category": "calendar",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "create_calendar_event": {
        "name": "create_calendar_event",
        "category": "calendar",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "update_calendar_event": {
        "name": "update_calendar_event",
        "category": "calendar",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "delete_calendar_event": {
        "name": "delete_calendar_event",
        "category": "calendar",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "find_free_time": {
        "name": "find_free_time",
        "category": "calendar",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    # Browser Automation
    "browser_open": {
        "name": "browser_open",
        "category": "browser",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "browser_navigate": {
        "name": "browser_navigate",
        "category": "browser",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "browser_inspect": {
        "name": "browser_inspect",
        "category": "browser",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "browser_find": {
        "name": "browser_find",
        "category": "browser",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "browser_click": {
        "name": "browser_click",
        "category": "browser",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "browser_fill": {
        "name": "browser_fill",
        "category": "browser",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "browser_type": {
        "name": "browser_type",
        "category": "browser",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "browser_select": {
        "name": "browser_select",
        "category": "browser",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "browser_check": {
        "name": "browser_check",
        "category": "browser",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "browser_uncheck": {
        "name": "browser_uncheck",
        "category": "browser",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "browser_scroll": {
        "name": "browser_scroll",
        "category": "browser",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "browser_press": {
        "name": "browser_press",
        "category": "browser",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "browser_screenshot": {
        "name": "browser_screenshot",
        "category": "browser",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "browser_extract": {
        "name": "browser_extract",
        "category": "browser",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "browser_back": {
        "name": "browser_back",
        "category": "browser",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "browser_auto_fill_form": {
        "name": "browser_auto_fill_form",
        "category": "browser",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    },
    "browser_submit": {
        "name": "browser_submit",
        "category": "browser",
        "risk": "warning",
        "execution": "backend",
        "requires_confirmation": True
    },
    "browser_close": {
        "name": "browser_close",
        "category": "browser",
        "risk": "safe",
        "execution": "backend",
        "requires_confirmation": False
    }
}

# JSON Declarations matching Gemini API functionDeclaration structure
GEMINI_TOOL_SCHEMAS = [
    {
        "name": "open_app",
        "description": "Open a desktop application from the allowed list: chrome, edge, firefox, vscode, cursor, pycharm, cmd, powershell, windows_terminal, explorer, notepad, notepad++, discord, spotify, vlc, obsidian, steam, task_manager, calculator, paint.",
        "parameters": {
            "type": "object",
            "properties": {
                "app_name": {
                    "type": "string",
                    "description": "The name of the application to open (e.g. chrome, edge, firefox, vscode, cursor, pycharm, cmd, powershell, windows_terminal, explorer, notepad, notepad++, discord, spotify, vlc, obsidian, steam, task_manager, calculator, paint)"
                }
            },
            "required": ["app_name"]
        }
    },
    {
        "name": "close_app",
        "description": "Terminate a running instance of any allowed application safely (chrome, edge, firefox, vscode, cursor, pycharm, cmd, powershell, windows_terminal, explorer, notepad, notepad++, discord, spotify, vlc, obsidian, steam, task_manager, calculator, paint).",
        "parameters": {
            "type": "object",
            "properties": {
                "app_name": {
                    "type": "string",
                    "description": "The name of the application to close (e.g. chrome, edge, firefox, vscode, cursor, pycharm, cmd, powershell, windows_terminal, explorer, notepad, notepad++, discord, spotify, vlc, obsidian, steam, task_manager, calculator, paint)"
                }
            },
            "required": ["app_name"]
        }
    },
    {
        "name": "read_directory",
        "description": "List files and directories inside the sandbox workspace.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "The folder path relative to workspace root (defaults to '.')"
                }
            }
        }
    },
    {
        "name": "create_folder",
        "description": "Create a new folder or nested directory tree inside the sandbox workspace.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "The folder path to create relative to workspace root"
                }
            },
            "required": ["path"]
        }
    },
    {
        "name": "read_file",
        "description": "Read text content of a UTF-8 encoded file within the sandbox workspace (fails for binaries or files >1MB).",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "The file path to read relative to workspace root"
                }
            },
            "required": ["path"]
        }
    },
    {
        "name": "write_file",
        "description": "Write or append text content to a file inside the sandbox workspace.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "The file path to write relative to workspace root"
                },
                "content": {
                    "type": "string",
                    "description": "The text content to write into the file"
                },
                "append": {
                    "type": "boolean",
                    "description": "Whether to append to the file instead of overwriting"
                }
            },
            "required": ["path", "content"]
        }
    },
    {
        "name": "manage_file",
        "description": "Perform file management: copy, move, or delete a file or directory in the sandbox workspace.",
        "parameters": {
            "type": "object",
            "properties": {
                "operation": {
                    "type": "string",
                    "description": "The operation to perform: 'copy', 'move', or 'delete'"
                },
                "source": {
                    "type": "string",
                    "description": "The source file or folder path relative to workspace"
                },
                "destination": {
                    "type": "string",
                    "description": "The destination path relative to workspace (required for copy and move)"
                }
            },
            "required": ["operation", "source"]
        }
    },
    {
        "name": "google_search",
        "description": "Search the internet for real-time information and top search result snippets.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The internet search query to execute"
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "get_weather",
        "description": "Get real-time weather conditions for a specified location (temperature, condition description, humidity, and wind).",
        "parameters": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "The location/city to retrieve weather for (e.g. 'New York', 'Tokyo, JP')"
                }
            },
            "required": ["location"]
        }
    },
    {
        "name": "open_map",
        "description": "Open an interactive Google Map for a given location.",
        "parameters": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "The location to search and display on the map"
                }
            },
            "required": ["location"]
        }
    },
    {
        "name": "get_navigation",
        "description": "Open real-time Google Maps directions/navigation for a target destination.",
        "parameters": {
            "type": "object",
            "properties": {
                "destination": {
                    "type": "string",
                    "description": "The destination address or place name to navigate to"
                }
            },
            "required": ["destination"]
        }
    },
    {
        "name": "play_spotify",
        "description": "Open and search/play a song, artist, or playlist directly in the native Spotify desktop application.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The music search query (e.g. song title, artist, playlist name)"
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "draft_email",
        "description": "Generate an email draft/preview based on recipient, purpose, and tone. Does NOT send.",
        "parameters": {
            "type": "object",
            "properties": {
                "recipient": {
                    "type": "string",
                    "description": "The email address of the recipient."
                },
                "subject": {
                    "type": "string",
                    "description": "Optional email subject. If missing, it will be automatically generated."
                },
                "purpose": {
                    "type": "string",
                    "description": "The goal or purpose of the email (e.g. extension request, meeting schedule)."
                },
                "tone": {
                    "type": "string",
                    "description": "The tone of the email: formal, casual, friendly, or urgent."
                }
            },
            "required": ["recipient", "purpose", "tone"]
        }
    },
    {
        "name": "send_email",
        "description": "Send a new email to a recipient with a subject and body.",
        "parameters": {
            "type": "object",
            "properties": {
                "recipient": {
                    "type": "string",
                    "description": "The email address of the recipient."
                },
                "subject": {
                    "type": "string",
                    "description": "The subject of the email."
                },
                "body": {
                    "type": "string",
                    "description": "The main content/body of the email."
                }
            },
            "required": ["recipient", "subject", "body"]
        }
    },
    {
        "name": "search_emails",
        "description": "Search inbox messages matching a search query (e.g. 'unread emails', 'from professor').",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The Gmail search query (e.g. 'from:amazon', 'is:unread', 'subject:urgent')."
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "read_email",
        "description": "Read text content and headers of a specific email message using message ID.",
        "parameters": {
            "type": "object",
            "properties": {
                "message_id": {
                    "type": "string",
                    "description": "The unique message ID of the email."
                }
            },
            "required": ["message_id"]
        }
    },
    {
        "name": "reply_email",
        "description": "Send a reply to an existing email thread using the message ID.",
        "parameters": {
            "type": "object",
            "properties": {
                "message_id": {
                    "type": "string",
                    "description": "The message ID of the email to reply to."
                },
                "reply_text": {
                    "type": "string",
                    "description": "The text content of the reply."
                }
            },
            "required": ["message_id", "reply_text"]
        }
    },
    {
        "name": "draft_whatsapp_message",
        "description": "Create a WhatsApp message draft.",
        "parameters": {
            "type": "object",
            "properties": {
                "contact": {
                    "type": "string",
                    "description": "The contact name or alias (e.g. Mom, Dad, Rahul) to send the message to."
                },
                "purpose": {
                    "type": "string",
                    "description": "The message purpose or content to draft."
                }
            },
            "required": ["contact", "purpose"]
        }
    },
    {
        "name": "send_whatsapp_message",
        "description": "Send a WhatsApp message to a contact.",
        "parameters": {
            "type": "object",
            "properties": {
                "contact": {
                    "type": "string",
                    "description": "The contact name or alias to send the message to."
                },
                "message": {
                    "type": "string",
                    "description": "The exact message text to send."
                }
            },
            "required": ["contact", "message"]
        }
    },
    {
        "name": "save_core_memory",
        "description": "Save long-term memory",
        "parameters": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": "The memory category (e.g. preference, project, goal, identity, habit, fact)"
                },
                "key": {
                    "type": "string",
                    "description": "The key of the memory (e.g. favorite_language, career_goal)"
                },
                "value": {
                    "type": "string",
                    "description": "The content/value of the memory"
                }
            },
            "required": ["category", "key", "value"]
        }
    },
    {
        "name": "retrieve_memory",
        "description": "Retrieve stored memories",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The query to search memories (leave empty to retrieve all)"
                }
            }
        }
    },
    {
        "name": "save_note",
        "description": "Save a markdown note",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "The title of the note"
                },
                "content": {
                    "type": "string",
                    "description": "The markdown content of the note"
                }
            },
            "required": ["title", "content"]
        }
    },
    {
        "name": "read_notes",
        "description": "Read and search notes",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Optional search term to filter notes"
                }
            }
        }
    },
    {
        "name": "schedule_reminder",
        "description": "Schedule a reminder or deferred autonomous task execution. The time must be an absolute ISO 8601 formatted datetime (e.g. YYYY-MM-DDTHH:MM:SS) resolved using the current system time provided in the instructions. Supports plain reminders (action_type='reminder') or autonomous tasks (e.g. action_type='send_email', 'open_app', etc. with parameters in action_payload). Supports optional recurrence ('daily', 'weekly', 'monthly') and category ('work', 'health', 'personal', 'urgent', 'general').",
        "parameters": {
            "type": "object",
            "properties": {
                "datetime": {
                    "type": "string",
                    "description": "The absolute target date and time in ISO 8601 format (YYYY-MM-DDTHH:MM:SS) when the reminder or task should trigger."
                },
                "note": {
                    "type": "string",
                    "description": "The reminder note message or task description (e.g. 'check the oven', 'send email to boss', 'take medicine')."
                },
                "action_type": {
                    "type": "string",
                    "description": "The type of action to perform at trigger time: 'reminder' (default spoken reminder), 'send_email', 'open_app', or other companion tool."
                },
                "action_payload": {
                    "type": "object",
                    "description": "Optional parameters dictionary for the scheduled action (e.g. for send_email: {'to': 'email@example.com', 'subject': '...', 'body': '...'}; for open_app: {'app_name': 'spotify'})."
                },
                "category": {
                    "type": "string",
                    "description": "Optional category: 'work', 'health', 'personal', 'urgent', 'general'."
                },
                "recurrence": {
                    "type": "string",
                    "description": "Optional recurrence frequency: 'daily', 'weekly', 'monthly'."
                }
            },
            "required": ["datetime", "note"]
        }
    },
    {
        "name": "get_reminders",
        "description": "List all active, untriggered scheduled reminders, optionally filtered by category.",
        "parameters": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": "Optional category filter (e.g. 'work', 'health', 'personal')."
                }
            }
        }
    },
    {
        "name": "delete_reminder",
        "description": "Delete or cancel a scheduled reminder by its unique ID.",
        "parameters": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "The unique ID of the reminder to delete."
                }
            },
            "required": ["id"]
        }
    },
    {
        "name": "snooze_reminder",
        "description": "Snooze an active reminder for a specified number of minutes (default 15).",
        "parameters": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "The unique ID of the reminder to snooze."
                },
                "minutes": {
                    "type": "integer",
                    "description": "Number of minutes to delay the reminder (default: 15)."
                }
            },
            "required": ["id"]
        }
    },
    {
        "name": "search_knowledge",
        "description": "Deep hybrid search (vector similarity + keyword search) across all stored memories, notes, and knowledge graph entities simultaneously.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search term or semantic question to look up."
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of items to return per category (default: 10)."
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "get_entity_info",
        "description": "Retrieve comprehensive profile and graph relationships for an entity (person, project, technology, concept, organization).",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "The name of the entity to inspect in the knowledge graph."
                }
            },
            "required": ["name"]
        }
    },
    {
        "name": "get_related_notes",
        "description": "Find semantically related notes using vector proximity in the Super Brain.",
        "parameters": {
            "type": "object",
            "properties": {
                "note_id": {
                    "type": "integer",
                    "description": "The integer ID of the note to find related documents for."
                },
                "limit": {
                    "type": "integer",
                    "description": "Number of related notes to return (default: 5)."
                }
            },
            "required": ["note_id"]
        }
    },
    {
        "name": "read_emails",
        "description": "Read emails from Gmail",
        "parameters": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of emails to retrieve (default 10)"
                }
            }
        }
    },
    {
        "name": "summarize_emails",
        "description": "Summarize unread emails",
        "parameters": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of emails to summarize"
                }
            }
        }
    },
    {
        "name": "scrape_url",
        "description": "Read and scrape the clean raw text content of a webpage.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "The webpage URL to scrape"
                }
            },
            "required": ["url"]
        }
    },
    {
        "name": "summarize_website",
        "description": "Fetch and generate a concise summary of a webpage content.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "The webpage URL to summarize"
                }
            },
            "required": ["url"]
        }
    },
    {
        "name": "research_topic",
        "description": "Perform structured, multi-source web research on a specific topic.",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "description": "The research query or topic description"
                },
                "sources": {
                    "type": "integer",
                    "description": "The maximum number of web sources to crawl (default 10)"
                }
            },
            "required": ["topic"]
        }
    },
    {
        "name": "news_digest",
        "description": "Gather the latest headlines and curate a Daily News Digest report for a topic.",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "description": "The news topic (e.g. 'Cybersecurity News', 'AI technology')"
                },
                "period": {
                    "type": "string",
                    "description": "The news age threshold (default '24h')"
                }
            },
            "required": ["topic"]
        }
    },
    {
        "name": "multi_page_research",
        "description": "Perform deep research across a large number of web sources (up to 20).",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "description": "The deep research topic query"
                },
                "max_sources": {
                    "type": "integer",
                    "description": "The maximum number of web sources to crawl (default 20)"
                }
            },
            "required": ["topic"]
        }
    },
    {
        "name": "get_calendar_calendars",
        "description": "Retrieve the list of all accessible Google Calendars for the authenticated user, including their IDs, summary titles, and access roles.",
        "parameters": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "get_calendar_events",
        "description": "Retrieve upcoming events from Google Calendar within a specific time window or matching a search query.",
        "parameters": {
            "type": "object",
            "properties": {
                "calendar_id": {
                    "type": "string",
                    "description": "ID of the calendar to query (defaults to 'primary')"
                },
                "time_min": {
                    "type": "string",
                    "description": "Start of time window in ISO 8601 format (e.g. '2026-09-09T09:00:00'). Defaults to current time."
                },
                "time_max": {
                    "type": "string",
                    "description": "Optional end of time window in ISO 8601 format (e.g. '2026-09-09T18:00:00')."
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of events to return (default 15)."
                },
                "query": {
                    "type": "string",
                    "description": "Optional text query to filter events by title or description."
                }
            }
        }
    },
    {
        "name": "create_calendar_event",
        "description": "Create and schedule a new event on Google Calendar with optional attendees, location, and description.",
        "parameters": {
            "type": "object",
            "properties": {
                "summary": {
                    "type": "string",
                    "description": "Title or summary of the event."
                },
                "start_time": {
                    "type": "string",
                    "description": "Start time in ISO format (e.g. '2026-09-09T14:00:00')."
                },
                "end_time": {
                    "type": "string",
                    "description": "End time in ISO format (e.g. '2026-09-09T15:00:00')."
                },
                "description": {
                    "type": "string",
                    "description": "Optional notes or details for the event."
                },
                "location": {
                    "type": "string",
                    "description": "Optional location or virtual meeting link."
                },
                "attendees": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    },
                    "description": "Optional list of attendee email addresses."
                },
                "calendar_id": {
                    "type": "string",
                    "description": "Target calendar ID (defaults to 'primary')."
                }
            },
            "required": ["summary", "start_time", "end_time"]
        }
    },
    {
        "name": "update_calendar_event",
        "description": "Update an existing Google Calendar event's summary, times, description, location, or attendees.",
        "parameters": {
            "type": "object",
            "properties": {
                "event_id": {
                    "type": "string",
                    "description": "Unique ID of the event to update."
                },
                "summary": {
                    "type": "string",
                    "description": "New title or summary."
                },
                "start_time": {
                    "type": "string",
                    "description": "New start time in ISO format (e.g. '2026-09-09T14:00:00')."
                },
                "end_time": {
                    "type": "string",
                    "description": "New end time in ISO format (e.g. '2026-09-09T15:00:00')."
                },
                "description": {
                    "type": "string",
                    "description": "New description or notes."
                },
                "location": {
                    "type": "string",
                    "description": "New location."
                },
                "attendees": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    },
                    "description": "New list of attendee emails."
                },
                "calendar_id": {
                    "type": "string",
                    "description": "Target calendar ID (defaults to 'primary')."
                }
            },
            "required": ["event_id"]
        }
    },
    {
        "name": "delete_calendar_event",
        "description": "Delete an existing event from Google Calendar by ID.",
        "parameters": {
            "type": "object",
            "properties": {
                "event_id": {
                    "type": "string",
                    "description": "Unique ID of the event to delete."
                },
                "calendar_id": {
                    "type": "string",
                    "description": "Target calendar ID (defaults to 'primary')."
                }
            },
            "required": ["event_id"]
        }
    },
    {
        "name": "find_free_time",
        "description": "Find available free time slots between two times by querying Google Calendar free/busy availability.",
        "parameters": {
            "type": "object",
            "properties": {
                "time_min": {
                    "type": "string",
                    "description": "Start of search window in ISO format (e.g. '2026-09-09T09:00:00'). Defaults to current time."
                },
                "time_max": {
                    "type": "string",
                    "description": "End of search window in ISO format (e.g. '2026-09-09T18:00:00'). Defaults to 24 hours after time_min."
                },
                "duration_minutes": {
                    "type": "integer",
                    "description": "Minimum required duration of free slot in minutes (default 30)."
                },
                "calendar_ids": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    },
                    "description": "List of calendar IDs to check for conflicts (default ['primary'])."
                }
            }
        }
    },
    {
        "name": "browser_open",
        "description": "Launch or activate the Chromium web browser session.",
        "parameters": {
            "type": "object",
            "properties": {
                "headless": {
                    "type": "boolean",
                    "description": "True for invisible headless mode, false for visible desktop browser window. Defaults to settings."
                }
            }
        }
    },
    {
        "name": "browser_navigate",
        "description": "Navigate to a website URL. Automatically handles cookie banners, checks security protocols, and returns page title and interactive elements summary.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "The destination web address (e.g. 'https://example.com' or 'https://seethapoly.edu.in')."
                }
            },
            "required": ["url"]
        }
    },
    {
        "name": "browser_inspect",
        "description": "Inspect the active webpage structure to discover interactive elements, form fields, links, and content.",
        "parameters": {
            "type": "object",
            "properties": {
                "filter_role": {
                    "type": "string",
                    "description": "Optional filter: 'button', 'link', 'textbox', 'combobox', 'checkbox'."
                }
            }
        }
    },
    {
        "name": "browser_find",
        "description": "Find a specific UI element using DOM semantic resolution, falling back to Vision AI if standard selectors fail.",
        "parameters": {
            "type": "object",
            "properties": {
                "description": {
                    "type": "string",
                    "description": "Natural language description or label of the element to locate (e.g. 'Contact Us', 'Apply Online', 'Submit')."
                }
            },
            "required": ["description"]
        }
    },
    {
        "name": "browser_click",
        "description": "Click a button, link, tab, or interactive element on the page.",
        "parameters": {
            "type": "object",
            "properties": {
                "target": {
                    "type": "string",
                    "description": "Element ID (e.g. 'elem_3'), button text, link title, or label to click."
                },
                "role": {
                    "type": "string",
                    "description": "Optional accessible role ('button', 'link', 'tab')."
                }
            },
            "required": ["target"]
        }
    },
    {
        "name": "browser_fill",
        "description": "Fill an input field or textarea with text.",
        "parameters": {
            "type": "object",
            "properties": {
                "target": {
                    "type": "string",
                    "description": "Element ID, input label, placeholder, or name attribute."
                },
                "value": {
                    "type": "string",
                    "description": "The text value to enter into the field."
                }
            },
            "required": ["target", "value"]
        }
    },
    {
        "name": "browser_type",
        "description": "Type text sequentially into an element with realistic keystrokes.",
        "parameters": {
            "type": "object",
            "properties": {
                "target": {
                    "type": "string",
                    "description": "Target input or element."
                },
                "text": {
                    "type": "string",
                    "description": "The text to type."
                }
            },
            "required": ["target", "text"]
        }
    },
    {
        "name": "browser_select",
        "description": "Select an option from a dropdown or combobox.",
        "parameters": {
            "type": "object",
            "properties": {
                "target": {
                    "type": "string",
                    "description": "Dropdown element ID, label, or name."
                },
                "value": {
                    "type": "string",
                    "description": "The option label or value to select."
                }
            },
            "required": ["target", "value"]
        }
    },
    {
        "name": "browser_check",
        "description": "Check a checkbox or radio button on the active page.",
        "parameters": {
            "type": "object",
            "properties": {
                "target": {
                    "type": "string",
                    "description": "Checkbox label, name, or element ID."
                }
            },
            "required": ["target"]
        }
    },
    {
        "name": "browser_uncheck",
        "description": "Uncheck a checkbox on the active page.",
        "parameters": {
            "type": "object",
            "properties": {
                "target": {
                    "type": "string",
                    "description": "Checkbox label, name, or element ID."
                }
            },
            "required": ["target"]
        }
    },
    {
        "name": "browser_scroll",
        "description": "Scroll the current page.",
        "parameters": {
            "type": "object",
            "properties": {
                "direction": {
                    "type": "string",
                    "description": "Direction to scroll: 'down', 'up', 'top', or 'bottom'."
                },
                "amount": {
                    "type": "integer",
                    "description": "Scroll amount in pixels (default 500)."
                }
            }
        }
    },
    {
        "name": "browser_press",
        "description": "Press a keyboard key on the active webpage.",
        "parameters": {
            "type": "object",
            "properties": {
                "key": {
                    "type": "string",
                    "description": "Key name (e.g. 'Enter', 'Escape', 'Tab', 'ArrowDown')."
                }
            },
            "required": ["key"]
        }
    },
    {
        "name": "browser_screenshot",
        "description": "Capture a screenshot of the active browser page for analysis or debugging.",
        "parameters": {
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "description": "Optional custom filename (e.g. 'admission_form.png')."
                },
                "full_page": {
                    "type": "boolean",
                    "description": "True to capture entire scrollable page, false for visible viewport."
                }
            }
        }
    },
    {
        "name": "browser_extract",
        "description": "Extract cleaned text content from the current webpage or a specific section.",
        "parameters": {
            "type": "object",
            "properties": {
                "selector": {
                    "type": "string",
                    "description": "Optional CSS selector to extract text from a specific container."
                }
            }
        }
    },
    {
        "name": "browser_back",
        "description": "Navigate back in browser history.",
        "parameters": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "browser_auto_fill_form",
        "description": "Autonomously inspect the page form, normalize field labels, retrieve stored user profile details (Name, Email, Phone, College, Roll Number, Department) from Super Brain memory, fill every field, and verify input values. If user asks to fill with random/test details, set allow_synthetic=True.",
        "parameters": {
            "type": "object",
            "properties": {
                "form_selector": {
                    "type": "string",
                    "description": "Optional ID or name of the target form if multiple forms exist."
                },
                "allow_synthetic": {
                    "type": "boolean",
                    "description": "Set to True if the user authorized filling missing fields with synthetic test data (e.g. 'fill with random details'). Defaults to False."
                }
            }
        }
    },
    {
        "name": "browser_submit",
        "description": "Submit a completed web form after validating fields and checking for CAPTCHA. Consequential action.",
        "parameters": {
            "type": "object",
            "properties": {
                "form_selector": {
                    "type": "string",
                    "description": "Optional ID or name of the form to submit."
                },
                "submit_button": {
                    "type": "string",
                    "description": "Optional label or ID of the submit button (defaults to 'Submit')."
                }
            }
        }
    },
    {
        "name": "browser_close",
        "description": "Close the active browser session.",
        "parameters": {
            "type": "object",
            "properties": {}
        }
    }
]
