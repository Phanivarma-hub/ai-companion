from gmail.gmail_client import send_message, GmailAuthRequiredError, GmailClientError

def send_email(recipient: str, subject: str, body: str) -> dict:
    """Dispatches email to Gmail API via the Gmail client."""
    try:
        result = send_message(recipient, subject, body)
        return {
            "success": True,
            "message": "Email sent successfully.",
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
            "message": f"Unexpected error during email dispatch: {str(e)}",
            "data": {}
        }
