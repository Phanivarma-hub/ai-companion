from typing import Dict, Any
from whatsapp.contact_manager import resolve_contact

def draft_whatsapp_message(contact: str, purpose: str) -> Dict[str, Any]:
    """
    Creates a natural-sounding draft for a WhatsApp message.
    Resolves contact aliases automatically and wraps the purpose in a friendly format.
    """
    resolved_contact = resolve_contact(contact)
    purpose_clean = purpose.strip()
    purpose_lower = purpose_clean.lower()
    
    # Generate a natural message body based on the purpose
    if any(p in purpose_lower for p in ["i'm ", "i am ", "i will ", "i'll ", "we will ", "we'll ", "can you ", "please "]):
        # The purpose is already phrased in first person or direct request
        message = f"Hey {resolved_contact}, {purpose_clean}"
    elif purpose_lower.startswith("tell ") or purpose_lower.startswith("say "):
        # Remove the leading "tell contact" and build clean phrasing
        words = purpose_clean.split()
        if len(words) > 2:
            # Reconstruct omitting 'tell' and the contact name (e.g. 'tell rahul i will be late' -> 'i will be late')
            phrase = " ".join(words[2:])
            # Capitalize first letter of phrase
            if phrase:
                phrase = phrase[0].upper() + phrase[1:]
            message = f"Hey {resolved_contact}, {phrase}"
        else:
            message = f"Hey {resolved_contact}, {purpose_clean}"
    else:
        # Default friendly message
        message = f"Hey {resolved_contact}, {purpose_clean}"

    # Normalize punctuation at the end
    if not message.endswith(('.', '!', '?')):
        message += '.'

    return {
        "success": True,
        "message": "WhatsApp draft generated successfully.",
        "data": {
            "contact": resolved_contact,
            "message": message
        }
    }
