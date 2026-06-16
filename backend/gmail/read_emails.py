from gmail.gmail_client import list_messages, GmailAuthRequiredError, GmailClientError

def read_emails(limit: int = 10) -> dict:
    """Reads inbox emails from Gmail."""
    try:
        # Use query 'label:INBOX' or just general inbox query
        results = list_messages(query="label:INBOX", max_results=limit)
        return {
            "success": True,
            "message": f"Retrieved {len(results)} email(s).",
            "data": {
                "emails": results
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
            "message": f"Unexpected error reading emails: {str(e)}",
            "data": {}
        }
