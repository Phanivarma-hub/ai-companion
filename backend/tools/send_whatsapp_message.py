from typing import Dict, Any
from whatsapp.contact_manager import resolve_contact
from whatsapp.whatsapp_controller import send_whatsapp_message_automation

def send_whatsapp_message(contact: str, message: str) -> Dict[str, Any]:
    """
    Sends a message to a contact using WhatsApp Desktop automation.
    Requires user confirmation modal on the frontend before execution.
    """
    resolved_contact = resolve_contact(contact)
    
    # Run the PyAutoGUI automation controller
    res = send_whatsapp_message_automation(resolved_contact, message)
    
    if res.get("success"):
        return {
            "success": True,
            "message": f"WhatsApp message successfully sent to {resolved_contact}.",
            "data": {
                "contact": resolved_contact,
                "message": message,
                "renderCard": True,
                "cardSpec": {
                    "title": "WhatsApp Message Sent",
                    "icon": "📱",
                    "body": f"Contact: {resolved_contact}\nStatus: Success",
                    "detail": f"Message: \"{message}\"",
                    "buttonText": "Open WhatsApp",
                    "buttonUrl": "whatsapp://"
                }
            }
        }
    else:
        return {
            "success": False,
            "message": f"Failed to send WhatsApp message: {res.get('error', 'Unknown automation error')}.",
            "data": {}
        }
