from gmail.gmail_client import get_message, GmailAuthRequiredError, GmailClientError

def read_email(message_id: str) -> dict:
    """Retrieves full details of a specific message ID."""
    try:
        result = get_message(message_id)
        return {
            "success": True,
            "message": "Email content retrieved successfully.",
            "data": {
                "sender": result.get("sender"),
                "subject": result.get("subject"),
                "body": result.get("body"),
                "timestamp": result.get("date"),
                "thread_id": result.get("threadId"),
                "message_id": result.get("id")
            }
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
            "message": f"Unexpected error during reading email: {str(e)}",
            "data": {}
        }
