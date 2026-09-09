import os
import json
import urllib.request
import urllib.error
from typing import Dict, Any, List, Optional

FALLBACK_MODELS = [
    "gemini-3.6-flash",
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash",
]

def call_gemini_api(prompt: str, system_instruction: str = None, response_schema: dict = None) -> str:
    from config import config_manager
    api_key = config_manager.get("gemini_api_key")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not configured in settings.")
    
    # Clean up the API key (trim whitespaces/quotes)
    api_key = api_key.strip().strip('"').strip("'")
    masked_key = api_key[:6] + "..." + api_key[-4:] if len(api_key) > 10 else "invalid_key"

    contents = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ]
    }
    
    if system_instruction:
        contents["systemInstruction"] = {
            "parts": [
                {"text": system_instruction}
            ]
        }
        
    if response_schema:
        contents["generationConfig"] = {
            "responseMimeType": "application/json",
            "responseSchema": response_schema
        }
        
    headers = {"Content-Type": "application/json"}
    payload = json.dumps(contents).encode("utf-8")
    
    last_error = None
    for model in FALLBACK_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        req = urllib.request.Request(
            url,
            data=payload,
            headers=headers,
            method="POST"
        )
        
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                res = json.loads(response.read().decode("utf-8"))
            text = res["candidates"][0]["content"]["parts"][0]["text"]
            return text
        except urllib.error.HTTPError as he:
            try:
                err_body = he.read().decode("utf-8")
            except Exception:
                err_body = "(could not read response body)"
            last_error = ValueError(f"Gemini API ({model}) returned HTTP Error {he.code}: {he.reason}. Body: {err_body}")
            if he.code in (429, 404, 500, 503):
                continue
            else:
                raise last_error
        except Exception as e:
            last_error = e
            continue

    if last_error:
        raise last_error
    raise ValueError("All Gemini fallback models exhausted without response.")

def classify_message_for_memory(message: str) -> Dict[str, Any]:
    """
    Classifies a user message to extract any long-term valuable memories.
    Supports extracting multiple distinct facts/preferences from one utterance.
    """
    system_instruction = (
        "You are an intelligent memory classifier for an AI personal assistant. "
        "Your task is to analyze the user's message and determine if it contains any information "
        "about their identity, career goals, personal preferences, project details, recurring habits, "
        "or key facts that should be remembered across sessions.\n\n"
        "Ignore temporary statements, greetings, casual chat, and general requests.\n"
        "Assign an importance score from 1 to 10:\n"
        "- 1-3: Temporary/minor details\n"
        "- 4-6: Useful habits, current projects, general preferences\n"
        "- 7-10: Core identity, long-term goals, absolute preferences."
    )
    
    response_schema = {
        "type": "OBJECT",
        "properties": {
            "save": {
                "type": "BOOLEAN",
                "description": "True if the message contains one or more items of long-term value to store."
            },
            "memories": {
                "type": "ARRAY",
                "description": "List of distinct memories extracted from the message.",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "category": {
                            "type": "STRING",
                            "enum": ["preference", "project", "goal", "identity", "habit", "fact"],
                            "description": "Category categorization."
                        },
                        "key": {
                            "type": "STRING",
                            "description": "Snake_case description of memory topic (e.g. 'favorite_language', 'career_goal')."
                        },
                        "value": {
                            "type": "STRING",
                            "description": "The exact summarized memory content."
                        },
                        "importance": {
                            "type": "INTEGER",
                            "description": "Importance score from 1-10."
                        }
                    },
                    "required": ["category", "key", "value", "importance"]
                }
            }
        },
        "required": ["save", "memories"]
    }
    
    prompt = f"User message: \"{message}\""
    
    try:
        response_text = call_gemini_api(prompt, system_instruction, response_schema)
        data = json.loads(response_text)
        
        # Populate backwards-compatible top-level keys if memories list exists
        memories = data.get("memories", [])
        if memories and len(memories) > 0:
            first = memories[0]
            data["category"] = first.get("category", "fact")
            data["key"] = first.get("key", "")
            data["value"] = first.get("value", "")
            data["importance"] = first.get("importance", 5)
            
        return data
    except Exception as e:
        print(f"[!] Error in classify_message_for_memory: {str(e)}")
        return {"save": False, "memories": [], "category": "fact", "key": "", "value": "", "importance": 1}
