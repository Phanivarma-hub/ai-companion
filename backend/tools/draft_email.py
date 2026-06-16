from typing import Optional

def draft_email(recipient: str, purpose: str, tone: str, subject: Optional[str] = None) -> dict:
    """
    Simulates email body and subject generation based on recipient, purpose, and tone.
    Returns a preview structure without sending.
    """
    # 1. Generate Subject if missing
    if not subject:
        if "extension" in purpose.lower():
            subject = "Request for Extension"
        elif "meeting" in purpose.lower() or "schedule" in purpose.lower():
            subject = "Meeting Request"
        elif "follow up" in purpose.lower():
            subject = "Following Up"
        else:
            # Fallback subject
            words = purpose.split()
            subject = " ".join(words[:4]).capitalize() + "..." if words else "Regarding Dhana AI"

    # 2. Generate Email Body based on purpose and tone
    body = ""
    salutation = "Dear Sir/Madam,"
    signoff = "Sincerely,\n[Your Name]"
    
    if tone == "formal":
        salutation = "Dear Recipient,"
        body = f"I hope this correspondence finds you well.\n\nI am writing to formally request {purpose}.\n\nThank you for your time and consideration."
        signoff = "Respectfully yours,\n[Your Name]"
    elif tone == "casual" or tone == "friendly":
        salutation = "Hi there,"
        body = f"Hope you're having a good day!\n\nJust wanted to reach out because I wanted to ask about {purpose}.\n\nLet me know if you have any questions."
        signoff = "Best,\n[Your Name]"
    elif tone == "urgent":
        salutation = "Hello,"
        body = f"Please read this urgent request.\n\nI require assistance with: {purpose}.\n\nPlease let me know as soon as you have checked this."
        signoff = "Thanks,\n[Your Name]"
    else:
        # Default/neutral tone
        salutation = "Hello,"
        body = f"I am writing to discuss the following: {purpose}."
        signoff = "Best regards,\n[Your Name]"
        
    formatted_body = f"{salutation}\n\n{body}\n\n{signoff}"

    # Return structured preview
    return {
        "success": True,
        "message": "Email draft generated successfully.",
        "data": {
            "recipient": recipient,
            "subject": subject,
            "body": formatted_body
        }
    }
