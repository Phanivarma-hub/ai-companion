"""
Visual Fallback Engine for Dhana AI.
Uses Gemini Vision models (gemini-2.5-flash) to identify UI targets from screenshots
when standard DOM and accessibility locators cannot resolve an element.
"""

import json
import logging
import urllib.request
import urllib.error
from typing import Dict, Any, Optional

from config import config_manager
from browser.browser_manager import get_browser_manager
from browser.element_resolver import resolve_locator

logger = logging.getLogger("VisionFallback")

VISION_MODELS = [
    "gemini-2.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash"
]


def identify_element_visually(page, description: str) -> Dict[str, Any]:
    """
    Takes a screenshot of the active page and asks Gemini Vision to locate the element.
    Returns identified text, role, or coordinate hints to guide browser interaction.
    """
    api_key = config_manager.get("gemini_api_key")
    if not api_key:
        return {
            "success": False,
            "message": "Gemini API key is not configured for visual fallback.",
            "data": {}
        }

    api_key = api_key.strip().strip('"').strip("'")

    # 1. Capture screenshot
    try:
        mgr = get_browser_manager()
        snap_res = mgr.take_screenshot()
        b64_image = snap_res.get("base64", "")
        if not b64_image:
            return {"success": False, "message": "Failed to capture screenshot for vision fallback."}
    except Exception as e:
        return {"success": False, "message": f"Screenshot capture error: {str(e)}"}

    prompt = f"""You are analyzing a screenshot of a webpage.
The user wants to interact with this target: "{description}".

Identify the exact visible text, button label, input placeholder, or nearby landmark for this element.
Respond in valid JSON with these fields:
{{
    "found": true/false,
    "element_type": "button" | "link" | "input" | "select" | "checkbox" | "text",
    "exact_text": "Exact visible text or label on the element",
    "placeholder": "Placeholder text if input field",
    "estimated_location": "top-left" | "top-right" | "center" | "bottom-left" | "bottom-right",
    "recommendation": "Specific advice on how to locate or click it"
}}
"""

    contents = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {
                        "inline_data": {
                            "mime_type": "image/png",
                            "data": b64_image
                        }
                    }
                ]
            }
        ],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.2
        }
    }

    payload = json.dumps(contents).encode("utf-8")
    headers = {"Content-Type": "application/json"}

    for model in VISION_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        req = urllib.request.Request(url, data=payload, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=25) as response:
                res_data = json.loads(response.read().decode("utf-8"))

            raw_json = res_data["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(raw_json)

            if parsed.get("found"):
                # Attempt to resolve locator using visually identified text or placeholder
                exact_text = parsed.get("exact_text")
                placeholder = parsed.get("placeholder")

                locator = None
                if exact_text:
                    locator = resolve_locator(page, exact_text)
                if not locator and placeholder:
                    locator = resolve_locator(page, placeholder)

                return {
                    "success": True,
                    "model_used": model,
                    "visual_analysis": parsed,
                    "locator_resolved": locator is not None,
                    "target_text": exact_text or placeholder,
                    "message": f"Vision identified target: '{exact_text or placeholder}' ({parsed.get('element_type')})."
                }
            else:
                return {
                    "success": False,
                    "message": f"Vision model could not identify an element matching '{description}'.",
                    "visual_analysis": parsed
                }

        except urllib.error.HTTPError as he:
            logger.warning(f"Vision API error on {model} ({he.code}): {he.reason}")
            if he.code in (429, 404, 500, 503):
                continue
            return {"success": False, "message": f"Vision API HTTP error {he.code}: {he.reason}"}
        except Exception as e:
            logger.error(f"Vision fallback failed on {model}: {e}")
            continue

    return {"success": False, "message": "Vision fallback failed across all models."}
