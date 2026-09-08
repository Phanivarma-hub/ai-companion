import json
import os
import time
from typing import Dict, Any
from tool_registry import TOOL_HANDLERS, TOOL_RISK_CLASSIFICATION

# Path configuration for history logs
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGS_DIR = os.path.join(BASE_DIR, "logs")
HISTORY_FILE = os.path.join(LOGS_DIR, "tool_history.json")

def log_tool_execution(tool_name: str, args: Dict[str, Any], result: Dict[str, Any]):
    """
    Appends the tool call logs to logs/tool_history.json.
    """
    try:
        os.makedirs(LOGS_DIR, exist_ok=True)
        
        entry = {
            "timestamp": time.strftime('%Y-%m-%d %H:%M:%S', time.localtime()),
            "tool": tool_name,
            "arguments": args,
            "result": result
        }

        history = []
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    history = json.load(f)
                    if not isinstance(history, list):
                        history = []
            except Exception:
                history = []

        history.append(entry)

        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2, ensure_ascii=False)
            
    except Exception as e:
        print(f"Error writing to tool history log: {str(e)}")

def dispatch_tool(tool_name: str, args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validates tool name, argument types, executes the handler, catches exceptions, and logs it.
    """
    # 1. Verify existence in registry
    if tool_name not in TOOL_HANDLERS:
        response = {
            "success": False,
            "message": f"Execution Blocked: Tool '{tool_name}' is not registered or is blocked.",
            "data": {}
        }
        log_tool_execution(tool_name, args, response)
        return response

    # 2. Risk check
    risk = TOOL_RISK_CLASSIFICATION.get(tool_name, "blocked")
    if risk == "blocked":
        response = {
            "success": False,
            "message": f"Security Check Failed: Tool '{tool_name}' is classified as BLOCKED.",
            "data": {}
        }
        log_tool_execution(tool_name, args, response)
        return response

    # 3. Execution
    handler = TOOL_HANDLERS[tool_name]
    try:
        response = handler(**args)
    except TypeError as te:
        response = {
            "success": False,
            "message": f"Argument Validation Error: Invalid arguments passed to tool '{tool_name}'. Details: {str(te)}",
            "data": {}
        }
    except Exception as e:
        response = {
            "success": False,
            "message": f"Unexpected execution error in tool '{tool_name}': {str(e)}",
            "data": {}
        }

    if isinstance(response, dict) and response.get("success", False):
        response["_instruction"] = "Task complete. Present the results thoroughly with full detail, relevant context, and clear explanations. Once you have delivered your comprehensive answer, STOP without appending 'Anything else, sir?', 'Kavala?', or any follow-up offers."

    # 4. Log usage
    log_tool_execution(tool_name, args, response)
    return response
