from gmail.gmail_client import list_messages, GmailAuthRequiredError, GmailClientError

def search_emails(query: str) -> dict:
    """Queries Gmail messages and returns matching entries."""
    try:
        results = list_messages(query)
        return {
            "success": True,
            "message": f"Search completed. Found {len(results)} message(s).",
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
            "message": f"Unexpected error during email search: {str(e)}",
            "data": {}
        }
