from gmail.gmail_client import reply_to_message, GmailAuthRequiredError, GmailClientError

def reply_email(message_id: str, reply_text: str) -> dict:
    """Dispatches reply to a specific email message to Gmail API via the Gmail client."""
    try:
        result = reply_to_message(message_id, reply_text)
        return {
            "success": True,
            "message": "Reply sent successfully.",
            "data": result
        }
    except GmailAuthRequiredError as ae:
        return {
            "success": False,
            "auth_required": True,
            "message": str(ae),
            "data": {}
        }
    except GmailClientError as ce:
        return {
            "success": False,
            "message": str(ce),
            "data": {}
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Unexpected error during reply dispatch: {str(e)}",
            "data": {}
        }
